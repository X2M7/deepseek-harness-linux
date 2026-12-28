#!/usr/bin/env bash
# Publish only the exact packages that passed the two native jobs.
set -euo pipefail
[[ "${GITHUB_REPOSITORY:?}" == X2M7/deepseek-harness-linux ]] || { echo "Refusing publication outside the Linux community repository" >&2; exit 2; }
tag=${GITHUB_REF_NAME:?}
[[ "$tag" == linux-lite-v0.4.0-rc.1-1 ]] || { echo "Unexpected Linux Lite release tag" >&2; exit 2; }
commit=${GITHUB_SHA:?}
artifacts=$(realpath "${1:?tested artifact directory required}")
here=$(cd "$(dirname "$0")" && pwd)
[[ "$(gh api "repos/$GITHUB_REPOSITORY/commits/$tag" --jq .sha)" == "$commit" ]]
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
for arch in amd64 arm64; do
    package="deepseek-harness-linux-lite-0.4.0-rc.1-1-$arch.deb"
    source="$artifacts/linux-lite-$arch-$commit"
    [[ "$(cat "$source/SHA256SUMS" | wc -l)" == 1 ]]
    (cd "$source"; sha256sum -c SHA256SUMS; sha256sum "$package" | cmp - SHA256SUMS)
    [[ "$(dpkg-deb -f "$source/$package" Package)" == deepseek-harness-lite-experiment ]]
    [[ "$(dpkg-deb -f "$source/$package" Version)" == 0.4.0~rc.1-1+lite ]]
    [[ "$(dpkg-deb -f "$source/$package" Architecture)" == "$arch" ]]
    log="memory-benchmark-$arch.log"
    grep -F 'PASS: previous Lite package upgraded and profile preserved' "$source/$log"
    grep -F 'PASS: patched MCP stdio handshake and tool call; DSH imports; tar and ZIP round trips' "$source/$log"
    grep -F 'PASS: installed native PTY and koffi' "$source/$log"
    grep -F 'PASS: pinned CLI 0.4.0-rc.1' "$source/$log"
    grep -F 'PASS: packaged private WebKitGTK view mounted' "$source/$log"
    grep -F 'PASS: normal window close reaped the owned Node Host' "$source/$log"
    cp "$source/$package" "$source/$log" "$stage/"
done
(cd "$stage"; sha256sum *.deb > SHA256SUMS)
owner=${GITHUB_REPOSITORY%%/*}
repository=${GITHUB_REPOSITORY#*/}
release_lookup() {
    gh api graphql -f query='query($owner: String!, $repository: String!, $tag: String!) { repository(owner: $owner, name: $repository) { release(tagName: $tag) { databaseId isDraft } } }' \
      -f owner="$owner" -f repository="$repository" -f tag="$tag"
}
metadata=$(release_lookup)
release_id=$(jq -r '.data.repository.release.databaseId // empty' <<<"$metadata")
if [[ -z "$release_id" ]]; then
    gh release create "$tag" --repo "$GITHUB_REPOSITORY" \
      --verify-tag --draft --prerelease --latest=false \
      --title "DeepSeek Harness Linux Lite 0.4.0-rc.1-1 (Developer Preview)" \
      --notes-file "$here/../RELEASE-NOTES.md"
    for attempt in 1 2 3 4 5; do
        metadata=$(release_lookup)
        release_id=$(jq -r '.data.repository.release.databaseId // empty' <<<"$metadata")
        [[ -n "$release_id" ]] && break
        sleep 2
    done
    [[ -n "$release_id" ]]
fi
endpoint="repos/$GITHUB_REPOSITORY/releases/$release_id"
release=$(gh api "$endpoint")
[[ "$(jq -r .tag_name <<<"$release")" == "$tag" ]]
is_draft=$(jq -r .draft <<<"$release")
for file in "$stage"/*; do
    name=${file##*/}
    expected="sha256:$(sha256sum "$file" | cut -d ' ' -f1)"
    actual=$(jq -r --arg name "$name" '[.assets[] | select(.name == $name) | .digest] | first // empty' <<<"$release")
    if [[ -z "$actual" ]]; then
        [[ "$is_draft" == true ]]
        gh release upload "$tag" "$file" --repo "$GITHUB_REPOSITORY"
    else
        [[ "$actual" == "$expected" ]]
    fi
done
release=$(gh api "$endpoint")
mapfile -t local_names < <(find "$stage" -maxdepth 1 -type f -printf '%f\n' | sort)
mapfile -t remote_names < <(jq -r '.assets[].name' <<<"$release" | sort)
[[ "${local_names[*]}" == "${remote_names[*]}" ]]
for name in "${local_names[@]}"; do
    expected="sha256:$(sha256sum "$stage/$name" | cut -d ' ' -f1)"
    actual=$(jq -r --arg name "$name" '[.assets[] | select(.name == $name) | .digest] | first // empty' <<<"$release")
    [[ "$actual" == "$expected" ]]
done
[[ "$(gh api "repos/$GITHUB_REPOSITORY/commits/$tag" --jq .sha)" == "$commit" ]]
if [[ "$is_draft" == true ]]; then
    gh release edit "$tag" --repo "$GITHUB_REPOSITORY" --draft=false --prerelease --latest=false
fi
gh api "$endpoint" | jq -e --arg tag "$tag" '.tag_name == $tag and .draft == false and .prerelease == true'
gh release view "$tag" --repo "$GITHUB_REPOSITORY" --json url,tagName,isPrerelease,isDraft
