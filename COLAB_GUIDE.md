# 🚀 Running in Google Colab

## Quick Start

1. **Upload the notebook**:
   - Go to [Google Colab](https://colab.research.google.com/)
   - Click `File > Upload notebook`
   - Upload `Dynamic_Price_Comparison_App.ipynb`

2. **Set your API keys**:
   - Get Anthropic API key from [console.anthropic.com](https://console.anthropic.com/)
   - Get TMDb API key from [themoviedb.org/settings/api](https://www.themoviedb.org/settings/api)
   - Update Step 2 in the notebook with your keys

3. **Run all cells**:
   - Click `Runtime > Run all`
   - The server will start and provide a public ngrok URL

4. **Test the API**:
   - Use the test cells at the bottom
   - Or visit the public URL + `/docs` for Swagger UI

## Required Packages

The notebook will install:
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `langchain` - AI orchestration
- `langchain-anthropic` - Anthropic integration
- `langgraph` - State machine
- `pyngrok` - Public URL tunneling
- `nest-asyncio` - Async support in Colab

## API Keys Needed

### Required:
- **Anthropic API Key**: For Claude AI models
  - Sign up at https://console.anthropic.com
  - Create API key in dashboard
  - Free tier available

- **TMDb API Key**: For movie streaming data
  - Sign up at https://www.themoviedb.org
  - Go to Settings > API
  - Request free API key (instant approval)

### Optional:
- **Kroger API**: For real grocery prices
  - Without it, the app uses mock data
  - Sign up at https://developer.kroger.com

## Notebook Structure

1. **Setup** (Cells 1-3): Install and configure
2. **Core Code** (Cells 4-7): Define models and logic
3. **FastAPI App** (Cell 8): Create API
4. **Server** (Cell 9): Start with ngrok
5. **Tests** (Cells 10-12): Example usage

## Features Demonstrated

✅ AI intent classification  
✅ Dynamic form generation  
✅ Price comparison (groceries & movies)  
✅ TMDb API integration  
✅ Streaming availability check  
✅ RESTful API design  

## Example API Usage

### Grocery Shopping
```python
import httpx

# Create session
response = httpx.post("http://localhost:8000/api/chat", json={
    "message": "I need to buy milk and eggs"
})
session_id = response.json()["session_id"]

# Submit form
result = httpx.post("http://localhost:8000/api/submit", json={
    "session_id": session_id,
    "form_values": {"items": ["Milk", "Eggs"]}
})
print(result.json()["comparison"])
```

### Movie Streaming
```python
# Create session
response = httpx.post("http://localhost:8000/api/chat", json={
    "message": "Where can I watch Inception?"
})
session_id = response.json()["session_id"]

# Submit form
result = httpx.post("http://localhost:8000/api/submit", json={
    "session_id": session_id,
    "form_values": {"movies": ["Inception"]}
})
print(result.json()["comparison"])
```

## Accessing from Frontend

Once the server is running, you can:

1. **Get the ngrok URL** from Cell 9 output
2. **Update frontend** to point to that URL:
   ```javascript
   // In frontend/src/lib/api.js
   const API_BASE = "https://your-ngrok-url.ngrok.io"
   ```
3. **Run frontend locally**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Limitations in Colab

⚠️ **Temporary URLs**: ngrok URLs change each session  
⚠️ **No persistent storage**: Sessions lost on restart  
⚠️ **Runtime limits**: Colab sessions timeout after inactivity  
⚠️ **Frontend**: React app must run locally  

## Production Deployment

For production, deploy to:
- **Railway**: railway.app
- **Render**: render.com
- **Fly.io**: fly.io
- **AWS/GCP/Azure**: Cloud platforms

See the main project README for full deployment instructions.

## Troubleshooting

**"Module not found" error**:
- Run Cell 1 to install dependencies
- Restart runtime if needed

**"API key not set" error**:
- Check Cell 2 has your actual API keys
- Remove placeholder text

**"Connection refused" error**:
- Wait a few seconds for server to start
- Check Cell 9 output for ngrok URL

**TMDb returns no results**:
- Verify API key is valid
- Check movie name spelling
- Some movies may not have US streaming data

## Full Project

The complete project with React frontend is at:
```
c:\Users\venka\OneDrive\Documents\dynamic-app\
```

To run the full stack locally:
```bash
# Backend
cd backend
docker-compose up -d

# Frontend
cd frontend
npm run dev
```

Visit:
- Backend: http://localhost:8000
- Frontend: http://localhost:5173

## Support

For issues or questions:
- Check the main project README
- Review Docker logs: `docker logs formbuilder-api`
- Test API at `/docs` endpoint
