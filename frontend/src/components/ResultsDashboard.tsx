'use client';

import React from 'react';
import { useAppStore } from '../store/useAppStore';
import { 
  Award, TrendingUp, Info, RotateCcw, 
  ThumbsUp, Smile, AlertTriangle, ArrowRight, CheckCircle2, XCircle
} from 'lucide-react';

export default function ResultsDashboard() {
  const { result, reset } = useAppStore();

  if (!result) return null;

  const {
    app_name: appName = 'Unknown App',
    app_metadata,
    ml_prediction,
    sentiment,
    reviews
  } = result;

  const developer = app_metadata?.developer || 'Unknown';
  const installTier = ml_prediction?.tier_label || 'Unknown';
  const willHit1M = ml_prediction?.will_hit_1m || false;
  // Convert percentage confidence (e.g. 50.5) to decimal fraction (e.g. 0.505) for circular gauge
  const confidence = ml_prediction?.confidence !== undefined ? ml_prediction.confidence / 100 : 0.5;
  const sentiments = sentiment || { overall: 'Neutral', positive_pct: 0, neutral_pct: 100, negative_pct: 0 };
  const topFeatures = ml_prediction?.top_features || [];
  const reviewsFetched = reviews?.length || 0;

  const confidencePct = Math.round(confidence * 100);

  return (
    <div className="w-full max-w-5xl mx-auto space-y-8 animate-fade-in pb-16">
      
      {/* Header and Reset */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-border/80 pb-6">
        <div>
          <span className="text-xs font-semibold text-cta bg-cta/10 border border-cta/20 px-3 py-1 rounded-full uppercase tracking-wider">Analysis Result</span>
          <h1 className="text-3xl font-extrabold text-foreground mt-2 leading-tight">{appName}</h1>
          <p className="text-muted text-sm mt-1">Published by <span className="text-foreground font-semibold">{developer}</span></p>
        </div>
        <button
          onClick={reset}
          className="flex items-center justify-center space-x-2 bg-background hover:bg-border text-foreground border border-border px-5 py-2.5 rounded-xl font-bold transition active:scale-[0.98] self-start"
        >
          <RotateCcw className="h-4 w-4" />
          <span>New Analysis</span>
        </button>
      </div>

      {/* Grid: 2 Columns */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Left Column: Success Prediction & Sentiment */}
        <div className="lg:col-span-7 space-y-8">
          
          {/* Prediction Card */}
          <div className="bg-secondary-card border border-border rounded-2xl p-8 shadow-premium relative overflow-hidden">
            <div className="absolute top-0 right-0 w-32 h-32 bg-gradient-to-br from-cta/10 to-transparent rounded-full blur-xl pointer-events-none" />
            
            <div className="flex items-center space-x-3 mb-6">
              <div className="p-2 bg-cta/15 rounded-lg text-cta">
                <Award className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-bold text-foreground">Success Probability</h3>
            </div>

            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-6">
              <div>
                <span className="text-xs text-muted font-semibold uppercase tracking-wider">Install Tier Estimate</span>
                <div className="text-3xl font-black text-foreground mt-1 tracking-tight flex items-center">
                  <span className="gradient-text">{installTier}</span>
                </div>
                
                <div className="mt-4 flex items-center space-x-2.5">
                  {willHit1M ? (
                    <div className="flex items-center space-x-2 text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-3.5 py-1.5 rounded-xl text-sm font-bold">
                      <CheckCircle2 className="h-4 w-4 fill-emerald-500/10" />
                      <span>Predicts 1M+ Success</span>
                    </div>
                  ) : (
                    <div className="flex items-center space-x-2 text-rose-400 bg-rose-500/10 border border-rose-500/20 px-3.5 py-1.5 rounded-xl text-sm font-bold">
                      <XCircle className="h-4 w-4 fill-rose-500/10" />
                      <span>Less than 1M Installs</span>
                    </div>
                  )}
                </div>
              </div>

              {/* Confidence Gauge */}
              <div className="relative flex flex-col items-center justify-center bg-background/50 border border-border/80 p-5 rounded-2xl w-40 h-40">
                <svg className="w-24 h-24 transform -rotate-90">
                  <circle
                    cx="48"
                    cy="48"
                    r="40"
                    className="stroke-border"
                    strokeWidth="8"
                    fill="transparent"
                  />
                  <circle
                    cx="48"
                    cy="48"
                    r="40"
                    className="stroke-cta transition-all duration-1000 ease-out"
                    strokeWidth="8"
                    fill="transparent"
                    strokeDasharray={2 * Math.PI * 40}
                    strokeDashoffset={2 * Math.PI * 40 * (1 - confidence)}
                  />
                </svg>
                <div className="absolute top-12 text-center">
                  <span className="text-2xl font-black text-foreground leading-none">{confidencePct}%</span>
                  <p className="text-[10px] text-muted font-bold uppercase tracking-wider mt-0.5">Confidence</p>
                </div>
              </div>
            </div>
          </div>

          {/* Sentiment Card */}
          <div className="bg-secondary-card border border-border rounded-2xl p-8 shadow-premium">
            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center space-x-3">
                <div className="p-2 bg-emerald-500/15 rounded-lg text-emerald-400">
                  <Smile className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-lg font-bold text-foreground">User Sentiment Analysis</h3>
                  <p className="text-xs text-muted mt-0.5">Evaluated by CardiffNLP RoBERTa model</p>
                </div>
              </div>
              <span className={`px-3 py-1 rounded-full text-xs font-bold border ${
                sentiments.overall === 'Positive' ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' :
                sentiments.overall === 'Negative' ? 'bg-rose-500/10 text-rose-400 border-rose-500/20' :
                'bg-amber-500/10 text-amber-400 border-amber-500/20'
              }`}>
                {sentiments.overall}
              </span>
            </div>

            {/* Progress Bars */}
            <div className="space-y-5">
              <div>
                <div className="flex justify-between text-sm font-semibold mb-1.5">
                  <span className="text-emerald-400 flex items-center gap-1.5">
                    <div className="w-2 h-2 rounded-full bg-emerald-400" />
                    Positive
                  </span>
                  <span className="text-foreground">{sentiments.positive_pct.toFixed(1)}%</span>
                </div>
                <div className="w-full h-2 bg-background rounded-full overflow-hidden border border-border/30">
                  <div className="h-full bg-emerald-500 rounded-full" style={{ width: `${sentiments.positive_pct}%` }} />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-sm font-semibold mb-1.5">
                  <span className="text-amber-400 flex items-center gap-1.5">
                    <div className="w-2 h-2 rounded-full bg-amber-400" />
                    Neutral
                  </span>
                  <span className="text-foreground">{sentiments.neutral_pct.toFixed(1)}%</span>
                </div>
                <div className="w-full h-2 bg-background rounded-full overflow-hidden border border-border/30">
                  <div className="h-full bg-amber-500 rounded-full" style={{ width: `${sentiments.neutral_pct}%` }} />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-sm font-semibold mb-1.5">
                  <span className="text-rose-400 flex items-center gap-1.5">
                    <div className="w-2 h-2 rounded-full bg-rose-400" />
                    Negative
                  </span>
                  <span className="text-foreground">{sentiments.negative_pct.toFixed(1)}%</span>
                </div>
                <div className="w-full h-2 bg-background rounded-full overflow-hidden border border-border/30">
                  <div className="h-full bg-rose-500 rounded-full" style={{ width: `${sentiments.negative_pct}%` }} />
                </div>
              </div>
            </div>

            <div className="mt-6 flex items-center justify-between text-xs text-muted border-t border-border/50 pt-4">
              <span>Fetched reviews size: {reviewsFetched}</span>
              <span className="flex items-center text-cta font-bold hover:underline cursor-pointer">
                <span>View Full Logs</span>
                <ArrowRight className="h-3 w-3 ml-1" />
              </span>
            </div>
          </div>
        </div>

        {/* Right Column: SHAP Feature Importance */}
        <div className="lg:col-span-5">
          <div className="bg-secondary-card border border-border rounded-2xl p-8 shadow-premium h-full">
            <div className="flex items-center space-x-3 mb-6">
              <div className="p-2 bg-amber-500/15 rounded-lg text-amber-400">
                <TrendingUp className="h-5 w-5" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-foreground">SHAP Feature Impact</h3>
                <p className="text-xs text-muted mt-0.5">Top inputs driving stacking prediction</p>
              </div>
            </div>

            <div className="space-y-6">
              {topFeatures.map((f, idx) => {
                const impactPercentage = Math.min(100, Math.round(f.impact * 100));
                
                return (
                  <div key={idx} className="space-y-1.5">
                    <div className="flex justify-between text-sm">
                      <span className="font-semibold text-foreground/90">{f.feature}</span>
                      <span className="text-xs font-mono text-muted">+{f.impact.toFixed(3)}</span>
                    </div>
                    <div className="relative w-full h-4 bg-background rounded-lg overflow-hidden border border-border/40">
                      <div 
                        className="h-full bg-gradient-to-r from-cta/50 to-cta/90 rounded-lg transition-all duration-1000 ease-out" 
                        style={{ width: `${impactPercentage}%` }} 
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="mt-8 p-4 bg-background/50 border border-border/60 rounded-xl flex items-start space-x-3">
              <Info className="h-5 w-5 text-muted mt-0.5 flex-shrink-0" />
              <p className="text-xs text-muted leading-relaxed">
                Feature impacts represent Shapley additive explanations (SHAP). High values indicate the parameter strongly pushed the prediction towards a higher download tier.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
