# CORS Configuration Guide

## Overview
This application supports flexible CORS (Cross-Origin Resource Sharing) configuration for both development and production environments.

## Quick Setup

### Option 1: Allow All Origins (Development/Testing)
In your `.env` file:
```bash
CORS_ORIGINS=*
ENVIRONMENT=development
```

This will allow requests from **any origin** (any browser, any IP, any domain).

### Option 2: Specific Origins (Production)
In your `.env` file:
```bash
CORS_ORIGINS=http://localhost:5173,https://yourdomain.com,http://192.168.1.100:3000
ENVIRONMENT=production
```

This will allow requests only from the specified origins.

## Configuration Details

### Environment Variables

**CORS_ORIGINS**
- Type: String (comma-separated list)
- Default: `http://localhost:5173,http://localhost:3000`
- Examples:
  - Allow all: `CORS_ORIGINS=*`
  - Multiple origins: `CORS_ORIGINS=http://localhost:5173,https://app.example.com,http://192.168.1.100:8080`
  - Single origin: `CORS_ORIGINS=https://myapp.com`

**ENVIRONMENT**
- Type: String
- Default: `development`
- Values: `development`, `production`, `staging`
- Note: If set to `development`, CORS will automatically allow all origins regardless of CORS_ORIGINS setting

### CORS Behavior

#### Development Mode (`ENVIRONMENT=development` or `CORS_ORIGINS=*`)
- ✅ Allows all origins (`*`)
- ✅ Allows all methods (GET, POST, PUT, DELETE, etc.)
- ✅ Allows all headers
- ❌ Credentials NOT supported (technical limitation with wildcard)
- ⏱️ Preflight cache: 1 hour

#### Production Mode (Specific origins)
- ✅ Allows only specified origins
- ✅ Allows all methods (GET, POST, PUT, DELETE, etc.)
- ✅ Allows all headers
- ✅ Credentials supported (cookies, auth headers)
- ⏱️ Preflight cache: 1 hour

### Exposed Headers
The following custom headers are exposed to frontend:
- `X-Process-Time` - Request processing time
- `Content-Disposition` - File download headers
- `Content-Type` - Response content type

## Common CORS Issues & Solutions

### Issue 1: "No 'Access-Control-Allow-Origin' header"
**Solution:** Set `CORS_ORIGINS=*` in your `.env` file

### Issue 2: "Credentials mode is 'include' but CORS is wildcard"
**Solution:** Either:
- Remove credentials from your frontend request, OR
- Specify exact origins instead of `*`

### Issue 3: "Preflight request doesn't pass"
**Solution:** Ensure:
- Your server is running
- `.env` file is loaded correctly
- Check logs for CORS configuration on startup

### Issue 4: "Different port/IP is blocked"
**Solution:** Add the specific origin to `CORS_ORIGINS`:
```bash
# Before
CORS_ORIGINS=http://localhost:5173

# After (add your IP/port)
CORS_ORIGINS=http://localhost:5173,http://192.168.1.100:8080,http://10.10.7.57:3000
```

## Testing CORS

### Test from Browser Console
```javascript
// Test if CORS is working
fetch('http://your-api-server:8000/api/v1/admin/quiz/test')
  .then(r => r.json())
  .then(data => console.log('CORS OK:', data))
  .catch(err => console.error('CORS Error:', err));
```

### Test with cURL
```bash
# Test preflight request
curl -X OPTIONS http://your-api-server:8000/api/v1/admin/quiz/test \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: POST" \
  -v

# Test actual request
curl http://your-api-server:8000/api/v1/admin/quiz/test \
  -H "Origin: http://localhost:3000" \
  -v
```

### PowerShell Test
```powershell
# Test endpoint with custom origin
$headers = @{
    "Origin" = "http://localhost:3000"
}
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/admin/quiz/test" -Headers $headers
```

## Digital Ocean Deployment

### App Platform
In your App settings:
- Set environment variable: `CORS_ORIGINS=*` (for testing)
- Or specify your frontend URL: `CORS_ORIGINS=https://your-frontend.ondigitalocean.app`

### Droplet
In your `.env` file on the droplet:
```bash
# Allow all (development)
CORS_ORIGINS=*
ENVIRONMENT=development

# Or specific (production)
CORS_ORIGINS=https://your-frontend-domain.com,https://your-app.example.com
ENVIRONMENT=production
```

## Security Best Practices

### Development
- ✅ Use `CORS_ORIGINS=*` for local testing
- ✅ Keep `ENVIRONMENT=development`

### Staging
- ⚠️ Use specific origins even in staging
- ⚠️ Example: `CORS_ORIGINS=https://staging-frontend.com`

### Production
- ❌ Never use `CORS_ORIGINS=*` in production
- ✅ Always specify exact origins
- ✅ Use HTTPS origins only
- ✅ Set `ENVIRONMENT=production`
- ✅ Example: `CORS_ORIGINS=https://app.example.com,https://www.example.com`

## Debugging CORS

### Check Application Logs
When the app starts, it logs the CORS configuration:
```
INFO: CORS: Allowing all origins (wildcard mode)
```
or
```
INFO: CORS: Allowing specific origins: ['http://localhost:5173', 'https://app.example.com']
```

### Browser DevTools
1. Open DevTools (F12)
2. Go to Network tab
3. Look for failed requests
4. Check Response Headers for `Access-Control-Allow-Origin`

### Common Headers to Check
- `Access-Control-Allow-Origin` - Should match your origin or be `*`
- `Access-Control-Allow-Methods` - Should include your HTTP method
- `Access-Control-Allow-Headers` - Should include your custom headers
- `Access-Control-Allow-Credentials` - Should be `true` for authenticated requests

## Example Configurations

### Local Development (Full Access)
```bash
ENVIRONMENT=development
CORS_ORIGINS=*
```

### Local Development (Specific Frontend)
```bash
ENVIRONMENT=development
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

### Production (Single Domain)
```bash
ENVIRONMENT=production
CORS_ORIGINS=https://myapp.com
```

### Production (Multiple Domains)
```bash
ENVIRONMENT=production
CORS_ORIGINS=https://myapp.com,https://www.myapp.com,https://app.myapp.com
```

### Mixed Local + Remote Testing
```bash
ENVIRONMENT=development
CORS_ORIGINS=http://localhost:5173,http://192.168.1.100:3000,http://10.10.7.57:8080
```

## Need More Help?

If you're still experiencing CORS issues:
1. Check the application logs for CORS configuration
2. Verify your `.env` file is being loaded
3. Restart the application after changing `.env`
4. Test with `CORS_ORIGINS=*` first to isolate the issue
5. Check browser console for specific CORS error messages
