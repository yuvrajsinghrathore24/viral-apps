import re
from pydantic import BaseModel, Field, field_validator

class PredictRequest(BaseModel):
    url: str = Field(..., description="Play Store or App Store URL")
    review_count: int = Field(200, ge=10, le=500, description="Number of reviews to analyze (default 200)")

    @property
    def platform(self) -> str:
        """Infer platform from the URL."""
        url_lower = self.url.lower()
        if "play.google.com" in url_lower:
            return "gplay"
        elif "apps.apple.com" in url_lower or "itunes.apple.com" in url_lower:
            return "apple"
        raise ValueError("Invalid URL: must be a Google Play Store or Apple App Store link")

    @property
    def app_id(self) -> str:
        """Extract App ID/Package Name from the URL."""
        url = self.url
        if self.platform == "gplay":
            # Extract query param 'id'
            match = re.search(r"[?&]id=([^&#/]+)", url)
            if match:
                return match.group(1)
            # Try matching clean package name directly if ID is in path
            match = re.search(r"store/apps/details/([^?&/]+)", url)
            if match:
                return match.group(1)
        else:
            # Extract Apple ID number, e.g., id310633997 or id/310633997
            match = re.search(r"/id(\d+)", url)
            if match:
                return match.group(1)
            match = re.search(r"id/(\d+)", url)
            if match:
                return match.group(1)
                
        raise ValueError("Could not extract App ID from the URL. Please verify the link format.")
