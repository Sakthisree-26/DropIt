# ♻️ E-WASTE PLATFORM

> A dual-role marketplace bridging individual consumers and industrial recyclers using AI and optimization algorithms.

## 🎨 NEOBRUTALISM DESIGN
- **Electric Blue** (#2E5BFF) primary color
- **Bold 4px** black borders everywhere
- **8px shadow** with no blur
- **All-caps typography** in bold/black weights
- Dark (#121212) and White (#FFFFFF) backgrounds

---

## 🚀 QUICK START

### Prerequisites
- Node.js 18+ and npm
- Python 3.9+
- Expo CLI
- iOS Simulator or Android Emulator (or physical device)

### Installation

```bash
# Clone the repository
cd "E waste Platform"

# Install client dependencies
cd client
npm install

# Install server dependencies
cd ../server
pip install -r requirements.txt

# Start the platform
cd ..
./start.sh
```

Or manually:

```bash
# Terminal 1: Start Backend
cd server
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2: Start Frontend
cd client
npm start
```

---

## 📱 FEATURES

### ✅ Implemented

#### User (Disposer) Flow
- ✅ **Photo Upload**: Camera + Gallery access with expo-image-picker
- ✅ **AI Classification**: MobileNetV2 image recognition (10 e-waste categories)
- ✅ **Price Estimation**: Instant market value based on category
- ✅ **Neobrutalist UI**: Electric blue theme with bold shadows
- ✅ **Error Handling**: Permission management and network error recovery

#### Recycler (Collector) Flow
- ✅ **Route Optimization**: TSP solver using Geoapify API
- ✅ **Map Visualization**: React Native Maps with polyline routes
- ✅ **Mock Locations**: 5 pickup points for testing

#### Backend APIs
- ✅ **POST /estimate-price**: ML image classification endpoint
- ✅ **POST /optimize-route**: Traveling Salesman Problem solver
- ✅ **GET /centers/nearby**: PostGIS geospatial queries
- ✅ **FastAPI Framework**: Auto-generated docs at `/docs`

### 🚧 Planned (Next Phase)

#### User Flow
- [ ] Nearby Centers Map (use PostGIS endpoint)
- [ ] QR Code Generation for bookings
- [ ] Booking/Pickup scheduling
- [ ] User authentication
- [ ] Transaction history

#### Recycler Flow
- [ ] QR Code Scanner
- [ ] Price adjustment interface
- [ ] Payment processing (UPI/Stripe)
- [ ] Pickup confirmation
- [ ] Recycler authentication

#### Backend
- [ ] User/Recycler auth system
- [ ] Booking CRUD endpoints
- [ ] QR code generation/validation
- [ ] Payment gateway integration
- [ ] Real-time notifications

---

## 🏗️ ARCHITECTURE

```
┌─────────────────────────────────────────────────────┐
│                    CLIENT (React Native + Expo)     │
│  ┌──────────────┐              ┌─────────────────┐ │
│  │  User Tab    │              │  Recycler Tab   │ │
│  │              │              │                 │ │
│  │ • Photo      │              │ • Map View      │ │
│  │   Upload     │              │ • TSP Routes    │ │
│  │ • AI Result  │              │ • Pickups       │ │
│  │ • Centers    │              │ • QR Scanner    │ │
│  └──────────────┘              └─────────────────┘ │
└─────────────────────────────────────────────────────┘
                         │
                         │ REST API
                         ▼
┌─────────────────────────────────────────────────────┐
│              SERVER (FastAPI + Python)              │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────┐ │
│  │  MLService   │  │  Logistics   │  │ Database  │ │
│  │              │  │  Service     │  │           │ │
│  │ • MobileNet  │  │ • Geoapify   │  │ • Supabase│ │
│  │   V2         │  │   API        │  │ • PostGIS │ │
│  │ • PyTorch    │  │ • TSP Solver │  │           │ │
│  └──────────────┘  └──────────────┘  └───────────┘ │
└─────────────────────────────────────────────────────┘
```

---

## 📂 PROJECT STRUCTURE

```
E waste Platform/
├── client/                     # React Native Frontend
│   ├── app/
│   │   ├── (tabs)/
│   │   │   ├── index.tsx      # User screen (photo upload)
│   │   │   └── recycler.tsx   # Recycler screen (map + TSP)
│   │   └── _layout.tsx        # Root layout
│   ├── components/
│   │   ├── NeoButton.tsx      # Neobrutalist button
│   │   ├── Map.tsx            # Map wrapper
│   │   └── ...
│   ├── constants/
│   │   ├── Colors.ts          # Neobrutalism color palette
│   │   └── Config.ts          # API endpoints
│   ├── context/
│   │   └── ThemeContext.tsx   # Dark/Light theme
│   └── package.json
│
├── server/                     # Python Backend
│   ├── main.py                # FastAPI routes
│   ├── MLService.py           # Image classification
│   ├── LogisticsService.py    # Route optimization
│   ├── database.py            # Supabase client
│   ├── schema.sql             # Database schema
│   ├── train.py               # ML training script
│   ├── requirements.txt
│   └── data/                  # ML dataset
│       ├── train/
│       ├── val/
│       └── test/
│
├── SETUP_GUIDE.md             # Complete setup instructions
├── PHOTO_UPLOAD_DOCS.md       # Photo feature documentation
└── start.sh                   # Quick start script
```

---

## 🔧 CONFIGURATION

### Client Configuration
Edit `client/constants/Config.ts`:
```typescript
export const API_CONFIG = {
  BASE_URL: 'http://localhost:8000', // Change for your environment
};
```

**Platform-specific URLs:**
- **iOS Simulator**: `http://localhost:8000`
- **Android Emulator**: `http://10.0.2.2:8000`
- **Physical Device**: `http://YOUR_LOCAL_IP:8000`

### Server Configuration
Create `server/.env`:
```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-anon-key
GEOAPIFY_API_KEY=your-geoapify-api-key
```

---

## 🎯 TECH STACK

### Frontend
- **Framework**: React Native 0.83 + Expo 55
- **Navigation**: Expo Router
- **Styling**: NativeWind (Tailwind CSS)
- **Maps**: React Native Maps
- **Image**: Expo Image Picker
- **TypeScript**: Full type safety

### Backend
- **Framework**: FastAPI 
- **ML**: PyTorch + TorchVision (MobileNetV2)
- **Database**: Supabase (PostgreSQL + PostGIS)
- **APIs**: Geoapify (route optimization)
- **Image Processing**: Pillow

---

## 📸 PHOTO UPLOAD FEATURE

### How It Works
1. User taps **📷 CAMERA** or **🖼️ GALLERY**
2. Selects/captures e-waste image
3. Image uploaded to `/estimate-price` endpoint
4. MobileNetV2 classifies into 10 categories
5. Server returns classification + price estimate
6. Results displayed in electric blue card

### Supported Categories
- Battery, Keyboard, Microwave, Mobile, Mouse
- PCB, Player, Printer, Television, Washing Machine

### Design
- Bold 4px black border
- 8px shadow offset
- Electric blue (#2E5BFF) results card
- Loading state with spinner
- Error handling with alerts

See [PHOTO_UPLOAD_DOCS.md](./PHOTO_UPLOAD_DOCS.md) for complete documentation.

---

## 🗺️ TSP ROUTE OPTIMIZATION

### How It Works
1. Recycler selects pickup locations (max 15)
2. Backend calls Geoapify Route Planner API
3. Returns optimized route solving TSP
4. Map displays route as polyline
5. Recycler follows most efficient path

### Current Implementation
- Mock locations in San Francisco
- Includes fallback if API unavailable
- Visual route on map with electric blue line

---

## 🎨 DESIGN SYSTEM

### Neobrutalism Principles
- **Bold Everything**: Thick borders, all-caps text
- **No Subtlety**: Maximum contrast, sharp corners
- **Flat Colors**: No gradients, solid fills
- **Harsh Shadows**: Large offsets, zero blur

### Color Palette
```typescript
{
  electricBlue: '#2E5BFF',  // Primary actions
  black: '#000000',         // Borders, text
  white: '#FFFFFF',         // Cards, text
  darkBg: '#121212',        // Dark mode background
}
```

### Typography
- **Headers**: 900 weight (black)
- **Body**: 700 weight (bold)
- **Case**: ALL CAPS for emphasis

---

## 🔑 API ENDPOINTS

### POST /estimate-price
Upload e-waste image for AI classification.

**Request**: `multipart/form-data` with image file  
**Response**:
```json
{
  "CLASSIFICATION": "Mobile",
  "ESTIMATED_VALUE": "$50 - $200",
  "MOCK_MODE": false,
  "MESSAGE": "WE ANALYZED YOUR JUNK..."
}
```

### POST /optimize-route
Solve TSP for pickup locations.

**Request**:
```json
{
  "locations": [
    {"lat": 37.78825, "lon": -122.4324},
    {"lat": 37.78925, "lon": -122.4334}
  ]
}
```

**Response**:
```json
{
  "DATA": [...optimized route coordinates],
  "MESSAGE": "ROUTE OPTIMIZED. TIME TO DRIVE."
}
```

### GET /centers/nearby
Find recycling centers near user.

**Query Params**: `lat`, `lon`, `radius` (meters)  
**Response**:
```json
{
  "DATA": [
    {
      "id": "uuid",
      "name": "RecycleHub",
      "address": "123 Main St",
      "distance": 1234.56
    }
  ]
}
```

---

## 🚀 DEPLOYMENT

### Client (Expo)
```bash
# Build for iOS
eas build --platform ios

# Build for Android
eas build --platform android

# Publish update
eas update
```

### Server (Backend)
```bash
# Using Docker
docker build -t ewaste-api .
docker run -p 8000:8000 ewaste-api

# Or deploy to Railway/Render/Fly.io
```

---

## 🧪 TESTING

### Run Backend Server
```bash
cd server
uvicorn main:app --reload
# Visit http://localhost:8000/docs for API docs
```

### Test Photo Upload
1. Start backend
2. Run `npm start` in client
3. Open app on simulator/device
4. Navigate to User tab
5. Upload photo
6. Verify classification

### Test Route Optimization
1. Navigate to Recycler tab
2. Tap "OPTIMIZE ROUTE"
3. Verify polyline appears on map

---

## 📚 DOCUMENTATION

- **[SETUP_GUIDE.md](./SETUP_GUIDE.md)** - Complete setup instructions
- **[PHOTO_UPLOAD_DOCS.md](./PHOTO_UPLOAD_DOCS.md)** - Photo upload feature details
- **Backend API Docs** - Visit `/docs` when server is running

---

## 🛣️ ROADMAP

### Phase 1 (Current)
- [x] Photo upload + AI classification
- [x] TSP route optimization
- [x] Neobrutalist UI foundation

### Phase 2 (Next)
- [ ] QR code system (generation + scanning)
- [ ] Nearby centers map integration
- [ ] Booking flow (user → recycler)
- [ ] Authentication system

### Phase 3 (Future)
- [ ] Payment integration
- [ ] Real-time notifications
- [ ] Advanced ML (damage assessment)
- [ ] Analytics dashboard

---

## 💡 GETTING HELP

- **Issues**: Check console logs in Expo dev tools
- **Backend Errors**: Visit `http://localhost:8000/docs` for API testing
- **Network Issues**: Ensure device and server on same WiFi
- **Permissions**: Check iOS Settings or Android App Info

---

## 📄 LICENSE

MIT License - Feel free to use this for your projects!

---

## 👨‍💻 AUTHOR

Built with ⚡ using React Native, FastAPI, and PyTorch

🎨 **Design**: Neobrutalism  
🤖 **AI**: MobileNetV2  
🗺️ **Optimization**: Traveling Salesman Problem  
♻️ **Purpose**: Sustainable E-Waste Management
