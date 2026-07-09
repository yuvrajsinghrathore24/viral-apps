import { create } from 'zustand';

export type AnalysisStatus = 'idle' | 'scraping' | 'sentiment' | 'predicting' | 'completed' | 'failed';

export interface SentimentData {
  overall: string;
  positive_pct: number;
  neutral_pct: number;
  negative_pct: number;
  count: number;
}

export interface FeatureImportance {
  feature: string;
  impact: number;
}

export interface PredictionDetails {
  tier: number;
  tier_label: string;
  will_hit_1m: boolean;
  confidence: number;
  tier_probabilities: Record<string, number>;
  top_features: FeatureImportance[];
  model_version: string;
}

export interface AppMetadata {
  developer: string;
  icon?: string;
  summary?: string;
  score?: number;
  genre?: string;
  price?: number;
  installs?: number | null;
}

export interface PredictionResult {
  status: string;
  app_id: string;
  platform: 'gplay' | 'apple';
  app_name: string;
  app_metadata: AppMetadata;
  ml_prediction: PredictionDetails;
  sentiment: SentimentData;
  reviews?: any[];
}

interface AppState {
  url: string;
  platform: 'gplay' | 'apple' | null;
  appId: string | null;
  taskId: string | null;
  status: AnalysisStatus;
  progress: number; // 0 to 100
  error: string | null;
  result: PredictionResult | null;
  
  setUrl: (url: string) => void;
  reset: () => void;
  startAnalysis: () => { platform: 'gplay' | 'apple', appId: string } | null;
  setTaskId: (taskId: string | null) => void;
  setStatus: (status: AnalysisStatus) => void;
  setProgress: (progress: number) => void;
  setError: (error: string | null) => void;
  setResult: (result: PredictionResult | null) => void;
}

export const useAppStore = create<AppState>((set, get) => ({
  url: '',
  platform: null,
  appId: null,
  taskId: null,
  status: 'idle',
  progress: 0,
  error: null,
  result: null,

  setUrl: (url) => set({ url }),
  
  reset: () => set({
    platform: null,
    appId: null,
    taskId: null,
    status: 'idle',
    progress: 0,
    error: null,
    result: null
  }),

  startAnalysis: () => {
    const { url } = get();
    set({ error: null, result: null });
    
    // Parse Google Play URLs
    if (url.includes('play.google.com')) {
      try {
        const urlObj = new URL(url);
        const appId = urlObj.searchParams.get('id');
        if (!appId) {
          set({ error: 'Invalid Google Play link. Missing app ID parameter (?id=...).' });
          return null;
        }
        set({ platform: 'gplay', appId, status: 'scraping', progress: 10 });
        return { platform: 'gplay', appId };
      } catch {
        set({ error: 'Invalid URL format.' });
        return null;
      }
    }
    
    // Parse Apple App Store URLs
    // e.g. https://apps.apple.com/us/app/whatsapp-messenger/id310633997
    if (url.includes('apps.apple.com')) {
      try {
        const regex = /\/id(\d+)/;
        const match = url.match(regex);
        if (!match || !match[1]) {
          set({ error: 'Invalid App Store link. Missing numeric ID (/id...).' });
          return null;
        }
        const appId = match[1];
        set({ platform: 'apple', appId, status: 'scraping', progress: 10 });
        return { platform: 'apple', appId };
      } catch {
        set({ error: 'Invalid URL format.' });
        return null;
      }
    }

    // Direct app ID fallback checks (mostly for easy testing)
    if (url.trim()) {
      const trimmed = url.trim();
      const isAppleId = /^\d+$/.test(trimmed);
      const platform = isAppleId ? 'apple' : 'gplay';
      set({ platform, appId: trimmed, status: 'scraping', progress: 10 });
      return { platform, appId: trimmed };
    }

    set({ error: 'Please enter a valid Google Play Store or Apple App Store link.' });
    return null;
  },

  setTaskId: (taskId) => set({ taskId }),
  setStatus: (status) => set({ status }),
  setProgress: (progress) => set({ progress }),
  setError: (error) => set({ error }),
  setResult: (result) => set({ result, status: 'completed', progress: 100 })
}));
