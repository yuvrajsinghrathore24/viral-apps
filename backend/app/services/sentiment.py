import torch
from transformers import pipeline as hf_pipeline

_pipeline_instance = None

def get_sentiment_pipeline():
    global _pipeline_instance
    if _pipeline_instance is None:
        print("Loading RoBERTa sentiment analysis pipeline...")
        # Check if CUDA is available
        device = 0 if torch.cuda.is_available() else -1
        # Load cardiffnlp/twitter-roberta-base-sentiment model
        _pipeline_instance = hf_pipeline(
            "sentiment-analysis",
            model="cardiffnlp/twitter-roberta-base-sentiment",
            device=device
        )
        print(f"RoBERTa sentiment pipeline loaded on device: {'cuda' if device == 0 else 'cpu'}")
    return _pipeline_instance

def analyze_reviews(reviews: list[str]) -> dict:
    """Analyze a list of review texts and return percentage distributions."""
    if not reviews:
        return {
            "overall": "Neutral",
            "positive_pct": 0.0,
            "neutral_pct": 100.0,
            "negative_pct": 0.0,
            "count": 0
        }

    pipe = get_sentiment_pipeline()
    
    # Process reviews in batches
    BATCH_SIZE = 16
    results = []
    
    # Clean and truncate reviews to 512 chars (RoBERTa limit)
    cleaned_reviews = [str(r)[:512] for r in reviews if r.strip()]
    if not cleaned_reviews:
        return {
            "overall": "Neutral",
            "positive_pct": 0.0,
            "neutral_pct": 100.0,
            "negative_pct": 0.0,
            "count": 0
        }
        
    for i in range(0, len(cleaned_reviews), BATCH_SIZE):
        batch = cleaned_reviews[i : i + BATCH_SIZE]
        try:
            batch_results = pipe(batch)
            results.extend(batch_results)
        except Exception as e:
            print(f"Error analyzing batch {i}: {e}")
            # Append neutral labels on error
            results.extend([{"label": "LABEL_1", "score": 0.5}] * len(batch))

    labels = [r["label"] for r in results]
    n = len(labels)
    
    # Map labels:
    # LABEL_0 -> negative
    # LABEL_1 -> neutral
    # LABEL_2 -> positive
    pos_count = labels.count("LABEL_2")
    neu_count = labels.count("LABEL_1")
    neg_count = labels.count("LABEL_0")
    
    pos_pct = round((pos_count / n) * 100, 1) if n > 0 else 0.0
    neu_pct = round((neu_count / n) * 100, 1) if n > 0 else 0.0
    neg_pct = round((neg_count / n) * 100, 1) if n > 0 else 0.0

    # Determine overall sentiment
    if pos_pct > neg_pct and pos_pct > neu_pct:
        overall = "Positive"
    elif neg_pct > pos_pct and neg_pct > neu_pct:
        overall = "Negative"
    else:
        overall = "Neutral"

    return {
        "overall":      overall,
        "positive_pct": pos_pct,
        "neutral_pct":  neu_pct,
        "negative_pct": neg_pct,
        "count":        n
    }
