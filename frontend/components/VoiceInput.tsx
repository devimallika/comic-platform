"use client";

import { useState, useRef, useCallback } from "react";
import { Mic, Square, Paperclip, Loader2 } from "lucide-react";
import { api } from "@/lib/api";

interface VoiceInputProps {
  onTranscript: (text: string) => void;
  allowUpload?: boolean;
  compact?: boolean;
}

interface SpeechRecognitionInstance {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onend: (() => void) | null;
  onerror: ((event: { error?: string }) => void) | null;
  start: () => void;
  stop: () => void;
}

interface SpeechRecognitionEventLike {
  resultIndex: number;
  results: ArrayLike<{
    isFinal: boolean;
    0: { transcript: string };
  }>;
}

export function VoiceInput({
  onTranscript,
  allowUpload = false,
  compact = false,
}: VoiceInputProps) {
  const [isListening, setIsListening] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState<string | null>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const startListening = useCallback(() => {
    setError(null);
    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionInstance;
      webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
    };
    const SpeechRecognition =
      win.SpeechRecognition || win.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setError("Voice input requires Chrome or Edge.");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    let finalTranscript = "";

    recognition.onresult = (event) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) {
          finalTranscript += event.results[i][0].transcript;
        } else {
          interim += event.results[i][0].transcript;
        }
      }
      const combined = (finalTranscript + interim).trim();
      setTranscript(combined);
      onTranscript(combined);
    };

    recognition.onend = () => setIsListening(false);
    recognition.onerror = (e) => {
      setError(e.error ? `Mic error: ${e.error}` : "Voice recognition stopped.");
      setIsListening(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  }, [onTranscript]);

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    setIsListening(false);
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const res = await api.transcribeVoice(file);
      if (res.text) {
        setTranscript(res.text);
        onTranscript(res.text);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Audio transcription failed");
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center gap-1.5">
        <button
          type="button"
          onClick={isListening ? stopListening : startListening}
          className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition ${
            isListening
              ? "border-red-400 bg-red-500 text-white animate-pulse"
              : "border-slate-700 bg-slate-800 text-slate-200 hover:border-pop-yellow hover:text-white"
          }`}
          title={isListening ? "Stop listening" : "Speak using microphone (Chrome/Edge)"}
        >
          {isListening ? (
            <>
              <Square className="h-3.5 w-3.5 fill-current" />
              {!compact && "Stop"}
            </>
          ) : (
            <>
              <Mic className="h-3.5 w-3.5" />
              {!compact && "Voice"}
            </>
          )}
        </button>

        {allowUpload && (
          <>
            <input
              ref={fileRef}
              type="file"
              accept="audio/*"
              onChange={handleUpload}
              className="hidden"
            />
            <button
              type="button"
              disabled={uploading}
              onClick={() => fileRef.current?.click()}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-semibold text-slate-200 transition hover:border-pop-yellow hover:text-white disabled:opacity-50"
              title="Upload voice memo (mp3, wav, m4a, webm) via Groq Whisper"
            >
              {uploading ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Paperclip className="h-3.5 w-3.5" />
              )}
              {!compact && (uploading ? "Transcribing..." : "Audio")}
            </button>
          </>
        )}
      </div>
      {transcript && !compact && (
        <p className="text-xs italic text-slate-400 line-clamp-2">
          &ldquo;{transcript}&rdquo;
        </p>
      )}
      {error && <p className="text-xs text-red-400">{error}</p>}
    </div>
  );
}
