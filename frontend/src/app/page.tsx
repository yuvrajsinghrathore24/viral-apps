'use client';

import React, { useEffect, useRef } from 'react';
import { useAppStore } from '../store/useAppStore';
import URLInputForm from '../components/URLInputForm';
import AnalysisProgress from '../components/AnalysisProgress';
import ResultsDashboard from '../components/ResultsDashboard';
import { Sparkles, Terminal, ShieldAlert, Cpu } from 'lucide-react';

const BACKEND_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function Home() {
  const { 
    url,
    status, 
    taskId, 
    setTaskId, 
    setStatus, 
    setProgress, 
    setError, 
    setResult, 
    reset 
  } = useAppStore();

  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const startAnalysisTask = async (platform: 'gplay' | 'apple', appId: string) => {
    try {
      setError(null);
      setTaskId(null);
      setStatus('scraping');
      setProgress(15);

      const resp = await fetch(`${BACKEND_URL}/api/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url,
          review_count: 50 // Standard count for analysis
        })
      });

      if (!resp.ok) {
        const errorData = await resp.json().catch(() => ({}));
        let errMsg = 'Failed to submit app for analysis. Verify API connectivity.';
        if (typeof errorData.detail === 'string') {
          errMsg = errorData.detail;
        } else if (Array.isArray(errorData.detail)) {
          errMsg = errorData.detail.map((err: any) => `${err.loc.join('.')}: ${err.msg}`).join(', ');
        } else if (errorData.detail) {
          errMsg = JSON.stringify(errorData.detail);
        }
        throw new Error(errMsg);
      }

      const data = await resp.json();
      if (data.task_id) {
        setTaskId(data.task_id);
      } else if (data.status === 'success' && data.result) {
        // Direct synchronous response fallback
        setResult(data.result);
      }
    } catch (e: any) {
      setError(e.message || 'Error occurred while connecting to the predictive service.');
      setStatus('failed');
      setProgress(0);
    }
  };

  // Poll task status
  useEffect(() => {
    if (!taskId) return;

    const pollTask = async () => {
      try {
        const resp = await fetch(`${BACKEND_URL}/api/status/${taskId}`);
        if (!resp.ok) return;

        const data = await resp.json();
        
        if (data.status === 'success' && data.result) {
          setResult(data.result);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
            pollIntervalRef.current = null;
          }
        } else if (data.status === 'failed') {
          setError(data.error || 'Celery task runner threw an unhandled exception.');
          setStatus('failed');
          setProgress(0);
          if (pollIntervalRef.current) {
            clearInterval(pollIntervalRef.current);
            pollIntervalRef.current = null;
          }
        } else if (data.status === 'pending' || data.status === 'enqueued') {
          // Keep at scraping state
          setStatus('scraping');
          setProgress(25);
        } else if (data.status === 'scraping') {
          setStatus('scraping');
          setProgress(35);
        } else if (data.status === 'sentiment') {
          setStatus('sentiment');
          setProgress(65);
        } else if (data.status === 'predicting') {
          setStatus('predicting');
          setProgress(85);
        }
      } catch (e: any) {
        // Silent error during polling (keep trying until timeout)
        console.error('Polling error:', e);
      }
    };

    // Run poll immediately
    pollTask();

    // Setup polling every 2 seconds
    pollIntervalRef.current = setInterval(pollTask, 2000);

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    };
  }, [taskId, setTaskId, setStatus, setProgress, setError, setResult]);

  const isLoading = status !== 'idle' && status !== 'completed' && status !== 'failed';

  return (
    <main className="flex-1 flex flex-col px-4 sm:px-8 max-w-7xl mx-auto w-full pt-16 relative">
      
      {/* Decorative background grid */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#1f293710_1px,transparent_1px),linear-gradient(to_bottom,#1f293710_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] pointer-events-none -z-10" />

      {/* Hero section */}
      {status === 'idle' && (
        <section className="text-center max-w-4xl mx-auto mt-8 mb-12 space-y-6">
          <div className="inline-flex items-center space-x-2 bg-cta/10 border border-cta/20 px-4 py-1.5 rounded-full text-xs font-semibold text-cta">
            <Sparkles className="h-4 w-4" />
            <span>Introducing Stacking Ensemble Predictions</span>
          </div>
          
          <h1 className="text-4xl sm:text-6xl font-black text-foreground tracking-tight leading-[1.1] max-w-3xl mx-auto">
            Predict Mobile App Success with <span className="gradient-text">PlayPredict AI</span>
          </h1>
          
          <p className="text-base sm:text-xl text-muted max-w-2xl mx-auto leading-relaxed">
            Harnessing CardiffNLP's RoBERTa NLP models and custom CatBoost, LightGBM, and XGBoost classifiers to predict install success and analyze user sentiments.
          </p>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-8 max-w-3xl mx-auto text-left">
            <div className="bg-secondary-card/60 border border-border/80 rounded-xl p-5 shadow-sm">
              <Cpu className="h-5 w-5 text-cta mb-3" />
              <h3 className="font-bold text-foreground text-sm">Stacking Ensembles</h3>
              <p className="text-xs text-muted mt-1 leading-relaxed">LightGBM, XGBoost, and CatBoost models combined with AUC weightings.</p>
            </div>
            <div className="bg-secondary-card/60 border border-border/80 rounded-xl p-5 shadow-sm">
              <Terminal className="h-5 w-5 text-emerald-400 mb-3" />
              <h3 className="font-bold text-foreground text-sm">RoBERTa Sentiments</h3>
              <p className="text-xs text-muted mt-1 leading-relaxed">Multi-class review classifications to measure user satisfaction score.</p>
            </div>
            <div className="bg-secondary-card/60 border border-border/80 rounded-xl p-5 shadow-sm">
              <ShieldAlert className="h-5 w-5 text-amber-400 mb-3" />
              <h3 className="font-bold text-foreground text-sm">Feature Importance</h3>
              <p className="text-xs text-muted mt-1 leading-relaxed">Full SHAP analysis mapping developer track records and updates.</p>
            </div>
          </div>
        </section>
      )}

      {/* Main interactive panel */}
      <div className="space-y-8 flex-1 mt-6">
        {status === 'idle' && (
          <URLInputForm onSubmit={startAnalysisTask} isLoading={isLoading} />
        )}
        
        {isLoading && (
          <AnalysisProgress />
        )}

        {status === 'completed' && (
          <ResultsDashboard />
        )}
        
        {status === 'failed' && (
          <div className="w-full max-w-3xl mx-auto">
            <AnalysisProgress />
            <div className="flex justify-center mt-6">
              <button
                onClick={reset}
                className="bg-cta hover:bg-cta-hover text-foreground font-bold px-6 py-3 rounded-xl transition shadow-lg active:scale-[0.98]"
              >
                Try Again
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Premium Footer */}
      <footer className="w-full text-center py-8 text-xs text-muted/60 border-t border-border/40 mt-16">
        <p>&copy; {new Date().getFullYear()} PlayPredict AI. Powered by FastAPI, Celery, and NextJS. All rights reserved.</p>
      </footer>
    </main>
  );
}
