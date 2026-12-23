# 🏗️ DANALYTICA - Production Architecture

## 🌐 Complete System Architecture

```
╔══════════════════════════════════════════════════════════════════════════╗
║                         INTERNET / USERS                                  ║
║                    (Desktop, Mobile, Tablet)                              ║
╚══════════════════════════════════════════════════════════════════════════╝
                                    │
                                    │ HTTPS (Port 443)
                                    ▼
╔══════════════════════════════════════════════════════════════════════════╗
║                        DNS LAYER (Domain Routing)                         ║
╠═══════════════════════════════════════════════════════════════════════════╣
║                                                                           ║
║  🌐 localhost              → Main Site                            ║
║  🌐 localhost:5000          → Dashboard                            ║
║  🌐 localhost:8501         → Original Analytics Tool               ║
║  🌐 enhanced.localhost     → Enhanced Analytics Tool ⚡            ║
║                                                                           ║
║  All pointing to → YOUR_SERVER_IP                                         ║
║                                                                           ║
╚══════════════════════════════════════════════════════════════════════════╝
                                    │
                                    │
                                    ▼
╔══════════════════════════════════════════════════════════════════════════╗
║                    NGINX (Reverse Proxy & Load Balancer)                 ║
║                          Port 80 (HTTP) → 443 (HTTPS)                    ║
╠═══════════════════════════════════════════════════════════════════════════╣
║                                                                           ║
║  📋 Responsibilities:                                                     ║
║     ✅ SSL/TLS Termination (Let's Encrypt certificates)                  ║
║     ✅ Domain-based routing (no port numbers!)                           ║
║     ✅ WebSocket support for Streamlit                                   ║
║     ✅ Static file serving & caching                                     ║
║     ✅ Gzip compression                                                  ║
║     ✅ Security headers                                                  ║
║     ✅ 200MB file upload limit                                           ║
║                                                                           ║
║  📂 Config: /etc/nginx/sites-available/geometrixpro                      ║
║                                                                           ║
╚══════════════════════════════════════════════════════════════════════════╝
                                    │
                    ┌───────────────┼───────────────┐
                    │               │               │
                    ▼               ▼               ▼
        ┌─────────────────┬─────────────────┬─────────────────┐
        │                 │                 │                 │
        │  FLASK APP      │  ORIGINAL TOOL  │  ENHANCED TOOL  │
        │  (Dashboard)    │  (Streamlit)    │  (Streamlit)    │
        │                 │                 │                 │
        └─────────────────┴─────────────────┴─────────────────┘


╔══════════════════════════════════════════════════════════════════════════╗
║                          APPLICATION LAYER                                ║
╚══════════════════════════════════════════════════════════════════════════╝

┌────────────────────────────────────────────────────────────────────────────┐
│  🔷 FLASK APPLICATION (Main Dashboard)                                     │
│  Port: 5000 (localhost only)                                               │
│  Domain: localhost:5000, localhost                           │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  📂 Files:                                                                 │
│     • app.py (Main Flask app)                                             │
│     • config.py (Configuration with auto env detection)                   │
│     • templates/dashboard.html (Dynamic tool URLs)                        │
│     • templates/pricing.html (Updated pricing)                            │
│     • static/* (CSS, JS, images)                                          │
│                                                                            │
│  🔧 Features:                                                              │
│     ✅ User authentication & registration                                  │
│     ✅ Dashboard with analytics tools                                      │
│     ✅ Trial system (7 days)                                               │
│     ✅ Payment integration (Flutterwave)                                   │
│     ✅ Tool launch/stop management                                         │
│     ✅ Auto-switches URLs (dev vs production)                              │
│                                                                            │
│  🚀 Server: Gunicorn (4 workers)                                          │
│  📦 Service: /etc/systemd/system/geometrixpro.service                     │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘


┌────────────────────────────────────────────────────────────────────────────┐
│  🔷 ORIGINAL ANALYTICS TOOL                                                │
│  Port: 8501 (localhost only)                                               │
│  Domain: localhost:8501                                            │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  📂 Files:                                                                 │
│     • Geometallurgy101_enhanced.py (Streamlit app)                        │
│     • .streamlit/config.toml (Production config)                          │
│                                                                            │
│  🔧 Features:                                                              │
│     ✅ Data upload & cleaning                                              │
│     ✅ Exploratory data analysis                                           │
│     ✅ Data visualization (all chart types)                                │
│     ✅ Machine learning (classification & regression)                      │
│     ✅ Statistical analysis                                                │
│     ✅ Time series analysis                                                │
│     ✅ 200MB file upload support                                           │
│                                                                            │
│  🚀 Server: Streamlit (built-in server)                                   │
│  📦 Service: /etc/systemd/system/streamlit-original.service               │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘


┌────────────────────────────────────────────────────────────────────────────┐
│  🔷 ENHANCED ANALYTICS TOOL ⚡ [NEW!]                                      │
│  Port: 8502 (localhost only)                                               │
│  Domain: enhanced.localhost                                        │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  📂 Files:                                                                 │
│     • Geometallurgy101_enhanced.py (Same file, different port!)           │
│     • .streamlit/config.toml (Production config)                          │
│                                                                            │
│  🔧 Features (Everything from Original PLUS):                             │
│     ✅ Mobile-responsive design (perfect on phones!)                       │
│     ✅ Touch-optimized interface                                           │
│     ✅ Premium UI/UX (Big Tech quality)                                    │
│     ✅ Battery icon branding (consistent theme)                            │
│     ✅ Time-based box plots (weekly/monthly/yearly)                        │
│     ✅ Advanced statistical insights                                       │
│     ✅ Professional animations & transitions                               │
│     ✅ Better performance on mobile devices                                │
│                                                                            │
│  🚀 Server: Streamlit (built-in server)                                   │
│  📦 Service: /etc/systemd/system/streamlit-enhanced.service               │
│                                                                            │
└────────────────────────────────────────────────────────────────────────────┘


╔══════════════════════════════════════════════════════════════════════════╗
║                         DATA & SECURITY LAYER                             ║
╚══════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────┐
│  🗄️  DATABASE (SQLite)                                                   │
│  Location: /var/www/geometrixpro/users.db                                │
│  Contains: Users, subscriptions, payments, consultations                 │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│  📁 FILE STORAGE                                                          │
│  Location: /var/www/geometrixpro/uploads/                                │
│  Max Size: 200MB per file                                                │
│  Served by: Nginx (cached, secured)                                      │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│  🔐 SSL CERTIFICATES (Let's Encrypt)                                     │
│  Managed by: Certbot                                                     │
│  Auto-renewal: Enabled                                                   │
│  Certificates for:                                                       │
│    • localhost                                                    │
│    • localhost:5000                                                │
│    • localhost:8501                                               │
│    • enhanced.localhost ⚡ [NEW!]                                 │
└─────────────────────────────────────────────────────────────────────────┘


╔══════════════════════════════════════════════════════════════════════════╗
║                        MONITORING & LOGGING                               ║
╚══════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────┐
│  📊 SYSTEMD JOURNALS                                                      │
│    • journalctl -u geometrixpro (Flask app logs)                         │
│    • journalctl -u streamlit-original (Original tool logs)               │
│    • journalctl -u streamlit-enhanced (Enhanced tool logs)               │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│  📋 NGINX LOGS                                                            │
│    • /var/log/nginx/access.log (All HTTP requests)                       │
│    • /var/log/nginx/error.log (Nginx errors)                             │
└─────────────────────────────────────────────────────────────────────────┘


╔══════════════════════════════════════════════════════════════════════════╗
║                         REQUEST FLOW EXAMPLES                             ║
╚══════════════════════════════════════════════════════════════════════════╝

1️⃣  USER VISITS DASHBOARD:
   
   User Browser
        │
        │ https://localhost:5000
        ▼
   Nginx (Port 443)
        │
        │ Proxy to localhost:5000
        ▼
   Flask App (Gunicorn)
        │
        │ Render dashboard.html
        ▼
   User sees: Dashboard with tool launch buttons


2️⃣  USER LAUNCHES ENHANCED TOOL:
   
   User clicks "Launch Enhanced" button
        │
        │ POST /launch_enhanced_tool
        ▼
   Flask starts Streamlit on port 8502
        │
        │ Redirect to: {{ tool_enhanced_url }}
        │   Development: http://localhost:8502
        │   Production:  https://enhanced.localhost
        ▼
   Nginx receives request
        │
        │ Route enhanced.localhost → localhost:8502
        ▼
   Streamlit Enhanced Tool
        │
        │ Render mobile-responsive UI
        ▼
   User sees: Professional analytics tool
              (No port number visible!)


3️⃣  USER UPLOADS FILE IN ENHANCED TOOL:
   
   User selects 50MB CSV file
        │
        │ Upload via WebSocket
        ▼
   Nginx
        │
        │ Check: maxUploadSize = 200M ✅
        │ Forward to: localhost:8502
        ▼
   Streamlit Enhanced Tool
        │
        │ Process with Pandas
        │ Generate visualizations
        ▼
   User sees: Interactive charts & ML results


╔══════════════════════════════════════════════════════════════════════════╗
║                    ENVIRONMENT CONFIGURATION                              ║
╚══════════════════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────────────────┐
│  DEVELOPMENT (Your Local Machine)                                        │
├─────────────────────────────────────────────────────────────────────────┤
│  FLASK_ENV=development                                                   │
│  FLASK_DEBUG=True                                                        │
│                                                                          │
│  URLs:                                                                   │
│    Flask App:      http://localhost:5000                                │
│    Original Tool:  http://localhost:8501                                │
│    Enhanced Tool:  http://localhost:8502                                │
│                                                                          │
│  Dashboard buttons open → localhost URLs                                 │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│  PRODUCTION (Live Server)                                                │
├─────────────────────────────────────────────────────────────────────────┤
│  FLASK_ENV=production                                                    │
│  FLASK_DEBUG=False                                                       │
│                                                                          │
│  URLs:                                                                   │
│    Flask App:      https://localhost:5000                         │
│    Original Tool:  https://localhost:8501                        │
│    Enhanced Tool:  https://enhanced.localhost                    │
│                                                                          │
│  Dashboard buttons open → domain URLs                                    │
│  NO CODE CHANGES NEEDED! Automatic switching! ✅                         │
└─────────────────────────────────────────────────────────────────────────┘


╔══════════════════════════════════════════════════════════════════════════╗
║                         KEY ADVANTAGES                                    ║
╚══════════════════════════════════════════════════════════════════════════╝

✅ **No Port Numbers Visible**
   Users see: enhanced.localhost ✅
   Not:      enhanced.localhost:8502 ❌

✅ **Professional Domain Structure**
   Each service has its own subdomain

✅ **Automatic Environment Detection**
   Same code works in dev and production

✅ **Mobile-Responsive**
   Enhanced tool works perfectly on phones

✅ **Secure**
   HTTPS everywhere, security headers, CSRF protection

✅ **Scalable**
   Easy to add more tools/services later

✅ **Easy to Maintain**
   Clear separation of concerns, good documentation

✅ **High Performance**
   Nginx caching, gzip compression, multi-worker Gunicorn

✅ **Reliable**
   Systemd auto-restart, health checks, monitoring


╔══════════════════════════════════════════════════════════════════════════╗
║                           DEPLOYMENT FLOW                                 ║
╚══════════════════════════════════════════════════════════════════════════╝

Local Machine                    Production Server
═══════════════                  ══════════════════

1. Edit files                    
   ├─ app.py
   ├─ config.py
   ├─ Geometallurgy101_enhanced.py
   └─ templates/dashboard.html
        │
        │ SCP upload
        ▼
                                 2. Files received
                                    /var/www/geometrixpro/
                                         │
                                         │
                                         ▼
                                 3. Run deploy_production.sh
                                    ├─ Backup
                                    ├─ Syntax check
                                    ├─ Create services
                                    ├─ Update Nginx
                                    └─ Start services
                                         │
                                         │
                                         ▼
                                 4. Obtain SSL (if needed)
                                    certbot --nginx -d enhanced.localhost
                                         │
                                         │
                                         ▼
                                 5. Services Running
                                    ├─ Flask (5000)
                                    ├─ Original (8501)
                                    └─ Enhanced (8502)
                                         │
                                         │
                                         ▼
Test in Browser  ◄──────────  6. Live! ✅
https://enhanced.localhost


═══════════════════════════════════════════════════════════════════════════

🎉 **Your DANALYTICA platform is architected for success!**

   Professional | Scalable | Secure | Mobile-Ready | Competitive

═══════════════════════════════════════════════════════════════════════════

