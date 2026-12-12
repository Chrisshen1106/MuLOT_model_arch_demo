import { access, readFile } from 'node:fs/promises'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

const privateTrace = new URL('./.local/hansig-images.json', import.meta.url)

function serveLocalImages({ middlewares }) {
  middlewares.use('/trace.json', async (_request, response, next) => {
    const available = await access(privateTrace).then(() => true, () => false)
    if (available) response.setHeader('X-MuLOT-Local-Images', '1')
    next()
  })
  middlewares.use('/__hansig-local', async (_request, response) => {
    try {
      const data = await readFile(privateTrace)
      response.setHeader('Content-Type', 'application/json')
      response.setHeader('Cache-Control', 'no-store')
      response.end(data)
    } catch {
      response.statusCode = 404
      response.end()
    }
  })
}

export default defineConfig({
  base: './',
  plugins: [
    vue(),
    {
      name: 'local-hansig-images',
      configureServer: serveLocalImages,
      configurePreviewServer: serveLocalImages,
    },
  ],
  server: { fs: { deny: ['.env', '.env.*', '*.{crt,pem}', '**/.git/**', '**/.local/**'] } },
})
