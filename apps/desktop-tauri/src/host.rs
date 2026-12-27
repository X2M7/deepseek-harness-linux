//! Own one standalone Web Host and validate its private launch announcement.

use std::{
    fs::{File, OpenOptions},
    io::{BufRead, BufReader},
    os::unix::fs::{OpenOptionsExt, PermissionsExt},
    path::Path,
    process::{Child, Command, Stdio},
    sync::mpsc,
    thread,
    time::{Duration, Instant},
};
use url::Url;

/// Accept only the exact loopback launch URL published by dsh web.
/// Never include the credential in error messages or diagnostics.
fn launch_url(line: &str) -> Option<Url> {
    let value = line.trim().strip_prefix("dsh web: ")?;
    let url = Url::parse(value).ok()?;
    if url.scheme() != "http"
        || url.host_str() != Some("127.0.0.1")
        || url.port().filter(|port| *port != 0).is_none()
        || !url.username().is_empty()
        || url.password().is_some()
        || url.path() != "/"
        || url.fragment().is_some()
    {
        return None;
    }
    let mut query = url.query_pairs();
    let (key, token) = query.next()?;
    if key != "token"
        || token.len() != 43
        || !token
            .bytes()
            .all(|c| c.is_ascii_alphanumeric() || c == b'-' || c == b'_')
        || query.next().is_some()
    {
        return None;
    }
    Some(url)
}

/// The window can navigate only within the owned Host authority.
pub fn same_origin(target: &Url, origin: &Url) -> bool {
    target.scheme() == origin.scheme()
        && target.origin() == origin.origin()
        && target.username().is_empty()
        && target.password().is_none()
}

pub struct OwnedHost {
    child: Child,
    _home_lock: File,
}

impl OwnedHost {
    /// Spawn the pinned CLI as a child, capture its login URL privately and
    /// reject missing or malformed readiness within the explicit deadline.
    pub fn launch(
        node: &Path,
        cli: &Path,
        home: &Path,
        timeout: Duration,
    ) -> Result<(Self, Url), String> {
        if !node.is_absolute() || !cli.is_absolute() || !home.is_absolute() {
            return Err("Runtime and experimental home paths must be absolute.".into());
        }
        if !node.is_file() || !cli.is_file() {
            return Err("The standalone Node.js or dsh CLI is missing.".into());
        }
        std::fs::create_dir_all(home)
            .map_err(|_| "Cannot create the experimental Harness home.")?;
        let metadata = std::fs::symlink_metadata(home)
            .map_err(|_| "Cannot inspect the experimental Harness home.")?;
        if !metadata.is_dir() || metadata.file_type().is_symlink() {
            return Err("The experimental Harness home must be an ordinary directory.".into());
        }
        std::fs::set_permissions(home, std::fs::Permissions::from_mode(0o700))
            .map_err(|_| "Cannot protect the experimental Harness home.")?;
        let lock = OpenOptions::new()
            .create(true)
            .truncate(false)
            .read(true)
            .write(true)
            .mode(0o600)
            .custom_flags(libc::O_NOFOLLOW)
            .open(home.join(".lite-instance.lock"))
            .map_err(|_| "Cannot open the experimental instance lock.")?;
        use std::os::fd::AsRawFd;
        // SAFETY: the descriptor belongs to the open file retained for the Host lifetime.
        if unsafe { libc::flock(lock.as_raw_fd(), libc::LOCK_EX | libc::LOCK_NB) } != 0 {
            return Err("This experimental Harness home is already in use.".into());
        }
        let node_dir = node
            .parent()
            .ok_or("Node executable has no parent directory.")?;
        let path = std::env::join_paths(std::iter::once(node_dir.to_path_buf()).chain(
            std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default()),
        ))
        .map_err(|_| "Cannot construct a private Node runtime PATH.")?;
        let child = Command::new(node)
            .arg(cli)
            .args([
                "--profile",
                "web",
                "--no-open",
                "--host",
                "127.0.0.1",
                "--port",
                "0",
            ])
            .env("DSH_HOME", home)
            .env("PATH", path)
            .env_remove("DEEPSEEK_API_KEY")
            .env_remove("NODE_OPTIONS")
            .env_remove("NODE_PATH")
            .env_remove("ELECTRON_RUN_AS_NODE")
            .current_dir(home)
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .map_err(|_| "Could not start the standalone Harness Host.")?;
        let mut host = Self {
            child,
            _home_lock: lock,
        };
        let stdout = host
            .child
            .stdout
            .take()
            .ok_or("Missing Host startup pipe.")?;
        let (tx, rx) = mpsc::sync_channel(1);
        thread::spawn(move || {
            let mut announcement = Some(tx);
            for line in BufReader::new(stdout).lines() {
                let Ok(line) = line else { break };
                if let Some(url) = launch_url(&line) {
                    if let Some(sender) = announcement.take() {
                        let _ = sender.send(url);
                    }
                }
                // Drain all later output. The token is never logged.
            }
        });
        match rx.recv_timeout(timeout) {
            Ok(url) => {
                if host
                    .child
                    .try_wait()
                    .map_err(|_| "Cannot inspect Host readiness.")?
                    .is_some()
                {
                    return Err("The Harness Host quit during startup.".into());
                }
                Ok((host, url))
            }
            Err(_) => {
                Err("The Harness Host did not announce an authenticated loopback URL.".into())
            }
        }
    }

    /// Ask the owned process to shut down, then reap it. Forced termination
    /// is a bounded last resort in this experimental carrier.
    pub fn stop(&mut self) {
        if matches!(self.child.try_wait(), Ok(Some(_))) {
            return;
        }
        // SAFETY: the PID belongs to our unreaped Child.
        unsafe {
            libc::kill(self.child.id() as libc::pid_t, libc::SIGTERM);
        }
        let deadline = Instant::now() + Duration::from_secs(5);
        while Instant::now() < deadline {
            if matches!(self.child.try_wait(), Ok(Some(_))) {
                return;
            }
            thread::sleep(Duration::from_millis(50));
        }
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

impl Drop for OwnedHost {
    fn drop(&mut self) {
        self.stop();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    const TOKEN: &str = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
    fn line(origin: &str) -> String {
        format!("dsh web: {origin}/?token={TOKEN}")
    }

    #[test]
    fn accepts_only_the_owned_bootstrap_shape() {
        assert!(launch_url(&line("http://127.0.0.1:12345")).is_some());
        for origin in [
            "http://localhost:12345",
            "http://127.0.0.2:12345",
            "https://127.0.0.1:12345",
            "http://127.0.0.1:0",
            "http://127.0.0.1",
            "http://evil.example:12345",
            "http://evil@127.0.0.1:12345",
        ] {
            assert!(launch_url(&line(origin)).is_none(), "{origin}");
        }
        assert!(launch_url(&format!("{}&token={TOKEN}", line("http://127.0.0.1:12345"))).is_none());
        assert!(launch_url("dsh web: http://127.0.0.1:12345/?token=short").is_none());
        assert!(launch_url(&format!("{}#fragment", line("http://127.0.0.1:12345"))).is_none());
    }

    #[test]
    fn owns_process_and_excludes_a_second_instance() {
        let directory = tempfile::tempdir().unwrap();
        let home = directory.path().join("home");
        let cli = directory.path().join("fixture.sh");
        std::fs::write(
            &cli,
            format!(
                "test \"$1\" = --profile && test \"$2\" = web && test \"$DSH_HOME\" -ef . || exit 12\nprintf '%s\\n' 'dsh web: http://127.0.0.1:12345/?token={TOKEN}'\nexec /bin/sleep 120\n"
            ),
        ).unwrap();
        let (mut host, url) =
            OwnedHost::launch(Path::new("/bin/sh"), &cli, &home, Duration::from_secs(3)).unwrap();
        assert_eq!(url.port(), Some(12345));
        assert!(
            OwnedHost::launch(Path::new("/bin/sh"), &cli, &home, Duration::from_secs(3)).is_err()
        );
        host.stop();
        assert!(host.child.try_wait().unwrap().is_some());
        drop(host);
        let (mut restarted, _) =
            OwnedHost::launch(Path::new("/bin/sh"), &cli, &home, Duration::from_secs(3)).unwrap();
        restarted.stop();
        assert!(restarted.child.try_wait().unwrap().is_some());
    }

    #[test]
    fn rejects_an_unauthenticated_or_invalid_child_announcement() {
        let directory = tempfile::tempdir().unwrap();
        let home = directory.path().join("home");
        let cli = directory.path().join("fixture.sh");
        std::fs::write(
            &cli,
            "printf '%s\\n' 'dsh web: http://127.0.0.1:12345/'\nexec /bin/sleep 120\n",
        )
        .unwrap();
        assert!(
            OwnedHost::launch(Path::new("/bin/sh"), &cli, &home, Duration::from_millis(50))
                .is_err()
        );
    }

    #[test]
    fn permits_only_same_authority_navigation() {
        let base = launch_url(&line("http://127.0.0.1:12345")).unwrap();
        assert!(same_origin(
            &Url::parse("http://127.0.0.1:12345/settings").unwrap(),
            &base
        ));
        for target in [
            "http://127.0.0.1:12346/",
            "https://127.0.0.1:12345/",
            "https://example.com/",
            "file:///tmp/file",
            "blob:http://127.0.0.1:12345/test",
            "http://u@127.0.0.1:12345/",
        ] {
            assert!(!same_origin(&Url::parse(target).unwrap(), &base));
        }
    }
}
