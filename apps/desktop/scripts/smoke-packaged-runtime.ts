/** Validate the assembled application, including native Office conversion outside ASAR. */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { parseArgs } from 'node:util'
import { desktopArtifactOutput, resolveDesktopBuildTarget, resolveDesktopTargetBuildPaths, unpackedDesktopPaths } from './desktop-build-paths.mjs'
import { DESKTOP_RUNTIME_FILE, readDesktopRuntime, verifyDesktopRuntime } from '../src/runtime-tree.ts'
import { verifyWindowsCode } from './windows-runtime-signature.mjs'
import { smokePreparedRuntime } from './smoke-prepared-runtime.ts'
import { resolveDesktopPackageTarget } from './package-target.ts'

const paths = resolveDesktopTargetBuildPaths()
const { values } = parseArgs({ options: { unsigned: { type: 'boolean', default: false }, 'skip-notarization': { type: 'boolean', default: false } }, allowPositionals: false })
const target = resolveDesktopBuildTarget()
const windows = target === 'win-x64'
const artifacts = desktopArtifactOutput(paths, { unsigned: values.unsigned, skipNotarization: values['skip-notarization'] }).directory
const { executable, resources } = unpackedDesktopPaths(artifacts, target)
const packageTarget = resolveDesktopPackageTarget(target)
const linux = packageTarget.platform === 'linux'
const runtime = join(resources, 'runtime')
const root = linux ? join(resources, 'dsh') : join(resources, 'app.asar', 'dsh')
const node = linux ? join(runtime, 'primary-runtime', 'dependencies', 'node', 'bin', 'node') : executable
// Linux ships a physical dsh directory. Verify the copied inventory against the sealed build before running it.
if (linux && !readFileSync(join(root, DESKTOP_RUNTIME_FILE)).equals(readFileSync(join(paths.dsh, DESKTOP_RUNTIME_FILE)))) {
  throw new Error('desktop runtime: packaged descriptor differs from preparation')
}
const descriptor = await verifyDesktopRuntime(linux ? root : paths.dsh, readDesktopRuntime(paths.dsh).release.version, packageTarget)
if (windows && !values.unsigned) await verifyWindowsCode(dirname(executable))
await smokePreparedRuntime(root, node, runtime, descriptor)
