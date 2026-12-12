import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { defineConfig, searchForWorkspaceRoot } from 'vite'
import vue from '@vitejs/plugin-vue'

const frontend = fileURLToPath(new URL('.', import.meta.url))
const publicSignatures = fileURLToPath(new URL('../data/signatures/', import.meta.url))
const localSignatures = new URL('../data/local/signatures/', import.meta.url)

function localSignatureServer() {
  return {
    name: 'local-signature-data',
    apply: 'serve',
    configureServer({ config, middlewares }) {
      const host = config.server.host
      if (host && !['127.0.0.1', 'localhost', '::1'].includes(host)) return

      middlewares.use('/__mulot-signatures', async (request, response, next) => {
        const file = (request.url ?? '').split('?')[0].slice(1)
        const isIndex = file === 'index.json'
        if (!['GET', 'HEAD'].includes(request.method) || (!isIndex && !/^[a-z][0-9]+[ab]?\.png$/.test(file))) {
          response.writeHead(404).end()
          return
        }
        try {
          const contents = await readFile(new URL(file, localSignatures))
          response.writeHead(200, {
            'Content-Type': isIndex ? 'application/json' : 'image/png',
            'Cache-Control': 'no-store',
          }).end(contents)
        } catch (error) {
          if (error.code === 'ENOENT' && isIndex) {
            response.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' }).end('{}')
          } else if (error.code === 'ENOENT') response.writeHead(404).end()
          else next(error)
        }
      })
    },
  }
}

export default defineConfig({
  base: './',
  plugins: [vue(), localSignatureServer()],
  build: { assetsInlineLimit: file => file.endsWith('.webp') ? false : undefined },
  server: {
    fs: {
      allow: [searchForWorkspaceRoot(frontend), publicSignatures],
      deny: ['.env', '.env.*', '*.{crt,pem}', '**/.git/**', '**/.local/**', '**/data/local/**'],
    },
  },
})
