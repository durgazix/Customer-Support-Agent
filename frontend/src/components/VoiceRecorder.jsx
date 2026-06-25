import { Mic, Square, Volume2 } from 'lucide-react'

export default function VoiceRecorder({
  isRecording,
  isSpeaking,
  isProcessing,
  disabled,
  onStart,
  onStop,
}) {
  const busy = disabled || isProcessing || isSpeaking

  return (
    <div className="flex flex-col items-center gap-4">
      {isSpeaking && (
        <div className="flex items-center gap-2 text-accent-light text-sm animate-pulse">
          <Volume2 className="w-4 h-4" />
          Agent is speaking...
        </div>
      )}

      <button
        onClick={isRecording ? onStop : onStart}
        disabled={busy && !isRecording}
        className={`relative w-24 h-24 rounded-full flex items-center justify-center transition-all ${
          isRecording
            ? 'bg-red-500/20 border-2 border-red-500 text-red-400'
            : busy
              ? 'bg-slate-700/50 border-2 border-slate-600 text-slate-500 cursor-not-allowed'
              : 'bg-accent/20 border-2 border-accent text-accent-light hover:bg-accent/30'
        }`}
      >
        {isRecording && (
          <span className="absolute inset-0 rounded-full border-2 border-red-500 animate-pulse-ring" />
        )}
        {isRecording ? <Square className="w-9 h-9" /> : <Mic className="w-9 h-9" />}
      </button>

      <p className="text-sm text-slate-400 text-center max-w-xs">
        {isRecording
          ? 'Recording... tap to send'
          : isProcessing
            ? 'Processing your voice...'
            : isSpeaking
              ? 'Listen to the agent response'
              : 'Tap microphone and speak your issue'}
      </p>
    </div>
  )
}
