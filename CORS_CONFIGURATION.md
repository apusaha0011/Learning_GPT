# CORS Configuration Guide

## Overview
This API supports Cross-Origin Resource Sharing (CORS) to allow frontend applications from any origin to access the backend API.

## Current Configuration

### Universal Access Mode (Default)
The API is configured with `CORS_ORIGINS=*` which allows **ALL origins** to access the API:
- ✅ Works with `localhost` (any port)
- ✅ Works with local IP addresses (e.g., `192.168.1.100`)
- ✅ Works with public IP addresses
- ✅ Works with domain names (e.g., `example.com`)
- ✅ Works from any browser
- ✅ Works after deployment (DigitalOcean, AWS, etc.)

### Configuration File
Edit `.env` to change CORS settings:

```bash
# Allow ALL origins (recommended for development and testing)
CORS_ORIGINS=*

# Or specify exact origins (production security)
CORS_ORIGINS=http://localhost:5173,https://yourdomain.com,https://app.yourdomain.com
```

## CORS Settings Applied

| Setting | Value | Description |
|---------|-------|-------------|
| `allow_origins` | `["*"]` | Allows requests from any origin |
| `allow_methods` | `["*"]` | Allows all HTTP methods (GET, POST, PUT, DELETE, etc.) |
| `allow_headers` | `["*"]` | Allows all request headers |
| `expose_headers` | `["X-Process-Time", "Content-Disposition", "Content-Type"]` | Headers exposed to browser |
| `allow_credentials` | `False` (with wildcard) | Credentials not allowed with `*` origin |
| `max_age` | `3600` | Browser caches preflight for 1 hour |

## Testing CORS

### Test from Browser Console
```javascript
fetch('http://your-api-host:8000/health')
  .then(response => response.json())
  .then(data => console.log('CORS works!', data))
  .catch(error => console.error('CORS error:', error));
```

### Check CORS Configuration
Visit: `http://your-api-host:8000/cors-info`

Returns:
```json
{
  "cors_enabled": true,
  "allow_all_origins": true,
  "configured_origins": ["*"],
  "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
  "allow_headers": ["*"],
  "expose_headers": ["X-Process-Time", "Content-Disposition", "Content-Type"],
  "allow_credentials": false,
  "max_age": 3600,
  "note": "CORS is configured to allow all origins when CORS_ORIGINS=* in .env"
}
```

### Test with cURL
```bash
# Test preflight request (OPTIONS)
curl -X OPTIONS \
  -H "Origin: http://example.com" \
  -H "Access-Control-Request-Method: POST" \
  -H "Access-Control-Request-Headers: Content-Type" \
  http://your-api-host:8000/api/v1/chat

# Test actual request
curl -X POST \
  -H "Origin: http://example.com" \
  -H "Content-Type: application/json" \
  -d '{"message": "test"}' \
  http://your-api-host:8000/api/v1/chat
```

## Production Security Considerations

### Option 1: Keep Wildcard (Easiest)
If your API is public and doesn't use sensitive authentication:
```bash
CORS_ORIGINS=*
```
**Pros:** Works everywhere, no configuration needed
**Cons:** Less secure for authenticated APIs

### Option 2: Specify Exact Origins (Most Secure)
For production with authentication:
```bash
CORS_ORIGINS=https://yourdomain.com,https://app.yourdomain.com,https://www.yourdomain.com
```
**Pros:** More secure, controls which sites can access API
**Cons:** Must update when adding new frontend domains

### Option 3: Dynamic Origin Whitelist (Advanced)
Modify `app/main.py` to dynamically validate origins based on patterns:
```python
allowed_patterns = [
    r"^https?://localhost:\d+$",
    r"^https://.*\.yourdomain\.com$",
    r"^https://yourdomain\.com$"
]
```

## Troubleshooting CORS Errors

### Error: "No 'Access-Control-Allow-Origin' header"
**Solution:** Ensure `CORS_ORIGINS=*` in `.env` and restart the server

### Error: "Credentials flag is true but Allow-Credentials is false"
**Solution:** If using credentials (cookies), specify exact origins instead of `*`:
```bash
CORS_ORIGINS=https://yourdomain.com
```

### Error: CORS works in development but not production
**Check:**
1. Ensure `.env` is deployed with `CORS_ORIGINS=*`
2. Restart the server after changing `.env`
3. Check firewall rules allow incoming requests
4. Verify HTTPS/HTTP protocol matches

### Error: Preflight request fails
**Solution:** Ensure the API server is running and accessible on the correct port

## Deployment Checklist

- [ ] `.env` file has `CORS_ORIGINS=*` (or specific origins)
- [ ] Server is accessible from the origin making requests
- [ ] Port is open in firewall (e.g., 8000 or 80/443)
- [ ] API is running (check with `/health` endpoint)
- [ ] Test with `/cors-info` endpoint
- [ ] Browser console shows no CORS errors

## Additional Resources

- FastAPI CORS Docs: https://fastapi.tiangolo.com/tutorial/cors/
- MDN CORS Guide: https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS
- CORS Spec: https://www.w3.org/TR/cors/
