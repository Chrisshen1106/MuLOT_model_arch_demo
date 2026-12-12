import { readFile } from 'node:fs/promises'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const signatures = new URL('../data/local/signatures/', import.meta.url)

function recordedSignatures() {
  return {
    name: 'recorded-signatures',
    async generateBundle() {
      // Pages has no dev middleware. Emit only images referenced by this trace.
      const trace = JSON.parse(await readFile(new URL('./public/trace.json', import.meta.url), 'utf8'))
      const manifest = JSON.parse(await readFile(new URL('index.json', signatures), 'utf8'))
      const keys = new Set([
        ...[...trace.training.batch, ...trace.preview.batch].flatMap(({ key }) => [key, key + 'a', key + 'b']),
        ...trace.inference.references.map(({ key }) => key),
        ...trace.inference.results.map(({ query }) => query.key),
      ])
      if (manifest.capture !== trace.capture || manifest.keys.length !== keys.size ||
          [...keys].some(key => !/^[bpqr]\d+[ab]?$/.test(key) || !manifest.keys.includes(key))) {
        this.error('data/local/signatures/index.json does not match trace.json')
      }
      this.emitFile({ type: 'asset', fileName: 'signatures/index.json', source: JSON.stringify(manifest) })
      for (const key of keys) {
        const source = await readFile(new URL(key + '.png', signatures))
        if (source.toString('ascii', 1, 4) !== 'PNG' || source.readUInt32BE(16) !== 220 || source.readUInt32BE(20) !== 150) {
          this.error(`Expected a 220 × 150 PNG for ${key}`)
        }
        this.emitFile({ type: 'asset', fileName: `signatures/${key}.png`, source })
      }
    },
    configureServer({ config, middlewares }) {
      const host = config.server.host
      if (host && !['127.0.0.1', 'localhost', '::1'].includes(host)) return

      middlewares.use('/signatures', async (request, response, next) => {
        const file = (request.url ?? '').split('?')[0].slice(1)
        const isIndex = file === 'index.json'
        if (!['GET', 'HEAD'].includes(request.method) || (!isIndex && !/^[bpqr]\d+[ab]?\.png$/.test(file))) {
          response.writeHead(404).end()
          return
        }
        try {
          const contents = await readFile(new URL(file, signatures))
          response.writeHead(200, {
            'Content-Type': isIndex ? 'application/json' : 'image/png',
            'Cache-Control': 'no-store',
          }).end(contents)
        } catch (error) {
          if (error.code === 'ENOENT') response.writeHead(404).end()
          else next(error)
        }
      })
    },
  }
}

export default defineConfig({
  base: './',
  plugins: [vue(), recordedSignatures()],
  server: {
    fs: {
      deny: ['.env', '.env.*', '*.{crt,pem}', '**/.git/**', '**/.local/**', '**/data/local/**'],
    },
  },
})
