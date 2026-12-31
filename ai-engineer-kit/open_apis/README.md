# Free Open APIs (Zero Key) & Official Free-Tier API Keys

## Security Rule (Must Read)
**Kabhi bhi GitHub se kisi aur ki leaked/random API keys mat uthao.**  
Yeh unsafe bhi hai aur kabhi bhi revoke ho sakti hain.

- Niche **24 live-verified Open APIs (2026-12-31)** hain jo **bina kisi API key ke** seedha aapke React, Next.js, Flutter, ya FastAPI apps mein chalti hain (curated from [`public-apis/public-apis`](https://github.com/public-apis/public-apis), 507k+ stars).
- Aur neeche **Official Free-Tier API Keys** ki list hai jaha 1 minute mein aap apni **khud ki legal free key** bana sakte ho aur `.env` ya Antigravity `Settings → Environment` mein save kar sakte ho.

---

## Quick Python Usage

```python
from open_apis.client import fetch_open_api_json, filter_open_apis

# Search weather APIs
print(filter_open_apis(category="Weather"))

# Live INR exchange rate (zero key)
print(fetch_open_api_json("https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR,EUR"))

# Live Delhi weather (zero key)
print(fetch_open_api_json("https://api.open-meteo.com/v1/forecast?latitude=28.61&longitude=77.21&current_weather=true"))

# India PIN Code lookup (zero key)
print(fetch_open_api_json("https://api.postalpincode.in/pincode/110001"))
```

## Via FastAPI (`/open-apis/...`)
- `GET /open-apis/catalog?category=Finance&q=crypto`
- `POST /open-apis/fetch` with `{"url": "https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR"}`

## Official Free-Tier API Keys (Get Your Own in 60s)
Full machine-readable list is in [`catalog.json`](./catalog.json) under `free_tier_key_apis`:
- **Gemini API:** `GEMINI_API_KEY` → https://aistudio.google.com/apikey
- **Groq Cloud:** `GROQ_API_KEY` → https://console.groq.com/keys
- **OpenRouter (`:free`):** `OPENROUTER_API_KEY` → https://openrouter.ai/keys
- **GitHub Models:** `GITHUB_TOKEN` → https://github.com/marketplace/models
- **Hugging Face:** `HF_TOKEN` → https://huggingface.co/settings/tokens
- **Cloudflare Workers AI:** `CLOUDFLARE_API_TOKEN` → https://dash.cloudflare.com/
- **OpenWeatherMap:** `OPENWEATHER_API_KEY` → https://openweathermap.org/api
- **TMDB Movies:** `TMDB_API_KEY` → https://www.themoviedb.org/settings/api
- **GNews:** `GNEWS_API_KEY` → https://gnews.io/
