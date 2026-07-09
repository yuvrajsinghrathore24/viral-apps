'use client';

import React from 'react';
import { useAppStore, AnalysisStatus } from '../store/useAppStore';
import { Loader2, CheckCircle2, Circle, AlertCircle } from 'lucide-react';

interface Step {
  id: string;
  name: string;
  desc: string;
  statuses: AnalysisStatus[];
}

export default function AnalysisProgress() {
  const { status, progress, error, platform, appId } = useAppStore();

  if (status === 'idle' || status === 'completed') return null;

  const steps: Step[] = [
    {
      id: 'scrape',
      name: 'Scraping Store Metadata',
      desc: `Fetching application description, category, developer details, size, and reviews for ${appId}...`,
      statuses: ['scraping', 'sentiment', 'predicting']
    },
    {
      id: 'sentiment',
      name: 'Running RoBERTa Sentiment Analysis',
      desc: 'Analyzing user reviews using HuggingFace CardiffNLP RoBERTa model to extract sentiment weights...',
      statuses: ['sentiment', 'predicting']
    },
    {
      id: 'predict',
      name: 'Evaluating Ensemble Predictions',
      desc: 'Feeding engineered features to LightGBM, CatBoost, and XGBoost stacking ensemble model...',
      statuses: ['predicting']
    }
  ];

  return (
    <div className="w-full max-w-3xl mx-auto bg-secondary-card border border-border rounded-2xl p-8 shadow-premium mt-8 transition-all duration-300">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-bold text-foreground">Inference Pipeline Running</h2>
          <p className="text-sm text-muted">Processing Celery task background execution on the worker.</p>
        </div>
        <span className="text-lg font-bold text-cta">{progress}%</span>
      </div>

      {/* Progress Bar */}
      <div className="w-full h-2 bg-background rounded-full overflow-hidden mb-8 border border-border/50">
        <div 
          className="h-full bg-gradient-to-r from-cta/80 to-cta rounded-full transition-all duration-500 ease-out shadow-[0_0_8px_rgba(124,58,237,0.5)]" 
          style={{ width: `${progress}%` }}
        />
      </div>

      {/* Step Indicators */}
      <div className="space-y-6">
        {steps.map((step, idx) => {
          const isDone = status !== 'failed' && (
            (step.id === 'scrape' && (status === 'sentiment' || status === 'predicting')) ||
            (step.id === 'sentiment' && status === 'predicting')
          );
          
          const isActive = status === step.statuses[0];
          const isPending = !isDone && !isActive;
          
          let icon = <Circle className="h-5 w-5 text-muted/30" />;
          let iconStyle = "text-muted/40";
          let labelStyle = "text-muted/60";
          
          if (isDone) {
            icon = <CheckCircle2 className="h-5 w-5 text-success fill-success/10" />;
            iconStyle = "text-success";
            labelStyle = "text-foreground font-semibold";
          } else if (isActive) {
            icon = <Loader2 className="h-5 w-5 text-cta animate-spin" />;
            iconStyle = "text-cta";
            labelStyle = "text-foreground font-bold";
          } else if (status === 'failed') {
            icon = <AlertCircle className="h-5 w-5 text-danger" />;
            iconStyle = "text-danger";
            labelStyle = "text-muted/50";
          }

          return (
            <div key={step.id} className="flex items-start space-x-4">
              <div className={`mt-0.5 p-1 bg-background border border-border/80 rounded-lg flex items-center justify-center ${iconStyle}`}>
                {icon}
              </div>
              <div className="flex-1">
                <h4 className={`text-base ${labelStyle}`}>{step.name}</h4>
                {isActive && (
                  <p className="text-sm text-muted mt-1 leading-relaxed animate-pulse">
                    {step.desc}
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {status === 'failed' && error && (
        <div className="mt-8 p-4 bg-danger/10 border border-danger/20 rounded-xl flex items-start space-x-3 text-danger">
          <AlertCircle className="h-5 w-5 mt-0.5 flex-shrink-0" />
          <div>
            <h5 className="font-bold text-sm">Pipeline Failure</h5>
            <p className="text-xs text-danger/80 mt-1 leading-relaxed">{error}</p>
          </div>
        </div>
      )}
    </div>
  );
}
