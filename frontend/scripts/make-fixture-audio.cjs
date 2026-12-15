const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const sandbox = {}
vm.runInNewContext(fs.readFileSync(require.resolve('lamejs/lame.all.js'), 'utf8'), sandbox)
const lame = sandbox.lamejs

const sampleRate = 44100
const output = path.join(__dirname, '..', 'public', 'mock')
fs.mkdirSync(output, { recursive: true })

for (const [name, frequency] of [['audio-a.mp3', 440], ['audio-b.mp3', 660]]) {
  const samples = new Int16Array(sampleRate)
  for (let i = 0; i < samples.length; i++) {
    const time = i / sampleRate
    const envelope = Math.min(1, time * 12, (1 - time) * 12)
    samples[i] = Math.round(Math.sin(2 * Math.PI * frequency * time) * envelope * 9000)
  }
  const encoder = new lame.Mp3Encoder(1, sampleRate, 96)
  const chunks = []
  for (let i = 0; i < samples.length; i += 1152) {
    const encoded = encoder.encodeBuffer(samples.subarray(i, i + 1152))
    if (encoded.length) chunks.push(Buffer.from(encoded))
  }
  chunks.push(Buffer.from(encoder.flush()))
  fs.writeFileSync(path.join(output, name), Buffer.concat(chunks))
}
