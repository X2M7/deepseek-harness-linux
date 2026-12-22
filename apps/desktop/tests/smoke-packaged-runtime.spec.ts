/** Exercise the Linux package verifier without starting the prepared Host. */
import { cpSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { DESKTOP_RUNTIME_FILE, writeDesktopRuntime } from '../src/runtime-tree.ts'
import { runtimeFixture } from './runtime-fixture.ts'

const state = vi.hoisted(() => ({
  directory: '',
  arch: 'x64' as 'x64' | 'arm64',
  smoke: vi.fn(),
}))
vi.mock('../scripts/desktop-build-paths.mjs', async importOriginal => ({
  ...await importOriginal<typeof import('../scripts/desktop-build-paths.mjs')>(),
  resolveDesktopBuildTarget: () => `linux-${state.arch}`,
  resolveDesktopTargetBuildPaths: () => ({ dsh: join(state.directory, 'prepared'), artifacts: state.directory }),
}))
vi.mock('../scripts/package-target.ts', () => ({
  resolveDesktopPackageTarget: () => ({ platform: 'linux', arch: state.arch }),
}))
vi.mock('../scripts/smoke-prepared-runtime.ts', () => ({ smokePreparedRuntime: state.smoke }))

const argv = process.argv
beforeEach(() => {
  vi.resetModules()
  vi.clearAllMocks()
  process.argv = [process.execPath, 'smoke-packaged-runtime.ts']
  state.directory = mkdtempSync(join(tmpdir(), 'linux-desktop-smoke-'))
})
afterEach(() => {
  process.argv = argv
  rmSync(state.directory, { recursive: true, force: true })
})

function assemble(arch: 'x64' | 'arm64') {
  state.arch = arch
  const prepared = join(state.directory, 'prepared')
  const fixture = runtimeFixture(prepared)
  const descriptor = writeDesktopRuntime(prepared, fixture.release, fixture.sharedPackages.map(entry => entry.name), {
    platform: 'linux', arch,
  })
  const resources = join(state.directory, arch === 'x64' ? 'linux-unpacked' : 'linux-arm64-unpacked', 'resources')
  const root = join(resources, 'dsh')
  cpSync(prepared, root, { recursive: true })
  return { descriptor, root, runtime: join(resources, 'runtime') }
}

it.each(['x64', 'arm64'] as const)('executes the installed %s standalone Node with the physical dsh tree', async (arch) => {
  const { root, runtime, descriptor } = assemble(arch)
  await import('../scripts/smoke-packaged-runtime.ts')
  expect(state.smoke).toHaveBeenCalledWith(root, join(runtime, 'primary-runtime', 'dependencies', 'node', 'bin', 'node'),
    runtime, descriptor)
})

it.each([
  [DESKTOP_RUNTIME_FILE, 'packaged descriptor differs from preparation'],
  ['package.json', 'integrity verification failed'],
])('rejects changed %s bytes before invoking the installed Host', async (path, error) => {
  const { root } = assemble('arm64')
  writeFileSync(join(root, path), '{}\n')
  await expect(import('../scripts/smoke-packaged-runtime.ts')).rejects.toThrow(error)
  expect(state.smoke).not.toHaveBeenCalled()
})
