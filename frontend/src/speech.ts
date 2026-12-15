// Preview-mode stand-in only: speaks a script with the browser's own Tamil voice.
// The real product plays ElevenLabs recordings from the server instead.
export function canSpeakTamil(): boolean {
  return typeof window !== 'undefined' && 'speechSynthesis' in window && window.speechSynthesis.getVoices().some(voice => voice.lang.toLowerCase().startsWith('ta'))
}
export function cancelSpeech() { if (typeof window !== 'undefined' && 'speechSynthesis' in window) window.speechSynthesis.cancel() }
export function speakTamil(text: string, onEnd: () => void, onError: () => void) {
  cancelSpeech()
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = 'ta-IN'
  const voice = window.speechSynthesis.getVoices().find(item => item.lang.toLowerCase().startsWith('ta'))
  if (voice) utterance.voice = voice
  utterance.onend = onEnd
  utterance.onerror = event => { if (event.error !== 'canceled' && event.error !== 'interrupted') onError() }
  window.speechSynthesis.speak(utterance)
}
