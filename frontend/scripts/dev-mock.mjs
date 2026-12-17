import { createMockServer, port } from './mock-api.mjs'

createMockServer().listen(port, () => {
  console.log(`mock backend listening on http://127.0.0.1:${port}`)
})
