'use client';

import React from 'react';
import { useAppStore } from '../store/useAppStore';
import { Play, Sparkles, Smartphone, AppWindow } from 'lucide-react';

interface URLInputFormProps {
  onSubmit: (platform: 'gplay' | 'apple', appId: string) => void;
  isLoading: boolean;
}

export default function URLInputForm({ onSubmit, isLoading }: URLInputFormProps) {
  const { url, setUrl, error, startAnalysis, reset } = useAppStore();

  const handleFormSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isLoading) return;
    
    const parsed = startAnalysis();
    if (parsed) {
      onSubmit(parsed.platform, parsed.appId);
    }
  };

  const setDemoUrl = (demoUrl: string) => {
    setUrl(demoUrl);
  };

  // Detect platform in real time for premium UI badge
  const isGplay = url.includes('play.google.com') || (!url.includes('apps.apple.com') && url.trim() && !/^\d+$/.test(url.trim()));
  const isApple = url.includes('apps.apple.com') || /^\d+$/.test(url.trim());
  const hasText = url.trim().length > 0;

  return (
    <div className="w-full max-w-3xl mx-auto bg-secondary-card border border-border rounded-2xl p-8 shadow-premium transition-all duration-300">
      <div className="flex items-center space-x-3 mb-6">
        <div className="p-2 bg-cta/15 rounded-lg text-cta">
          <Sparkles className="h-6 w-6" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-foreground">Analyze Store URL</h2>
          <p className="text-sm text-muted">Enter a Google Play Store app link or Apple App Store link below.</p>
        </div>
      </div>

      <form onSubmit={handleFormSubmit} className="space-y-4">
        <div className="relative">
          <input
            type="text"
            className="w-full bg-background border border-border focus:border-cta focus:ring-1 focus:ring-cta text-foreground rounded-xl py-4 pl-4 pr-32 outline-none transition-all placeholder:text-muted/60 text-base"
            placeholder="https://play.google.com/store/apps/details?id=..."
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            disabled={isLoading}
          />
          
          {hasText && (
            <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center space-x-2">
              {isGplay && (
                <span className="hidden sm:inline-flex items-center px-2.5 py-1 rounded-md text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  <AppWindow className="h-3.5 w-3.5 mr-1" />
                  Google Play
                </span>
              )}
              {isApple && (
                <span className="hidden sm:inline-flex items-center px-2.5 py-1 rounded-md text-xs font-semibold bg-sky-500/10 text-sky-400 border border-sky-500/20">
                  <Smartphone className="h-3.5 w-3.5 mr-1" />
                  App Store
                </span>
              )}
            </div>
          )}
        </div>

        {error && (
          <p className="text-sm text-danger mt-1 pl-1 font-medium">{error}</p>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pt-2 gap-4">
          {/* Quick-start Links */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-semibold text-muted/80 mr-1 uppercase tracking-wider">Try Demos:</span>
            <button
              type="button"
              onClick={() => setDemoUrl('https://play.google.com/store/apps/details?id=com.whatsapp')}
              className="text-xs bg-background hover:bg-border text-foreground border border-border/80 px-3 py-1.5 rounded-lg transition"
              disabled={isLoading}
            >
              WhatsApp (Play Store)
            </button>
            <button
              type="button"
              onClick={() => setDemoUrl('https://apps.apple.com/us/app/whatsapp-messenger/id310633997')}
              className="text-xs bg-background hover:bg-border text-foreground border border-border/80 px-3 py-1.5 rounded-lg transition"
              disabled={isLoading}
            >
              WhatsApp (App Store)
            </button>
          </div>

          <button
            type="submit"
            className="flex items-center justify-center space-x-2 bg-cta hover:bg-cta-hover active:scale-[0.98] text-foreground font-bold px-6 py-3.5 rounded-xl transition-all shadow-lg hover:shadow-cta/30 disabled:opacity-50 disabled:cursor-not-allowed text-base"
            disabled={isLoading || !url.trim()}
          >
            {isLoading ? (
              <div className="h-5 w-5 border-2 border-foreground/30 border-t-foreground rounded-full animate-spin" />
            ) : (
              <>
                <Play className="h-4.5 w-4.5 fill-current" />
                <span>Analyze App</span>
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
