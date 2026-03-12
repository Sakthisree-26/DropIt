# E-WASTE PLATFORM SETUP GUIDE

## 🎨 NEOBRUTALISM THEME
- **Primary Color**: Electric Blue (#2E5BFF)
- **Background**: Dark (#121212) / White (#FFFFFF)
- **Accent**: Black (#000000)
- **Shadow**: Bold 8px offset, no blur

## 📱 CLIENT SETUP

### 1. Install Dependencies
```bash
cd client
npm install
```

### 2. Configure API Endpoint
Edit `client/constants/Config.ts`:
- **iOS Simulator**: `http://localhost:8000`
- **Android Emulator**: `http://10.0.2.2:8000`
- **Physical Device**: `http://YOUR_LOCAL_IP:8000` (e.g., `http://192.168.1.100:8000`)

### 3. Run the App
```bash
npm start
# Then press 'i' for iOS, 'a' for Android, or 'w' for web
```

## 🔧 SERVER SETUP

### 1. Install Python Dependencies
```bash
cd server
pip install -r requirements.txt
```

### 2. Create Environment File
Create `server/.env`:
```env
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
GEOAPIFY_API_KEY=your_geoapify_key
```

### 3. Run the Backend
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 🎯 IMPLEMENTED FEATURES

### ✅ User Flow (Disposer)
- [x] Photo upload (Camera + Gallery)
- [x] AI classification (MobileNetV2)
- [x] Instant price estimation
- [x] Neobrutalist UI design
- [ ] Nearby centers map view (backend ready)
- [ ] QR code generation for booking
- [ ] Booking system

### ✅ Recycler Flow (Collector)
- [x] TSP route optimization (Geoapify API)
- [x] Map visualization with polyline
- [x] Mock pickup locations
- [ ] QR code scanner
- [ ] Price adjustment interface
- [ ] Payment integration

### ✅ Backend APIs
- [x] `/estimate-price` - ML classification
- [x] `/optimize-route` - TSP solver
- [x] `/centers/nearby` - PostGIS geospatial query
- [ ] Authentication endpoints
- [ ] Booking CRUD endpoints
- [ ] QR code generation/validation

## 🚀 WHAT'S NEW

### Photo Upload Feature
- **Camera Access**: Tap "📷 CAMERA" to take a live photo
- **Gallery Access**: Tap "🖼️ GALLERY" to select existing photo
- **AI Analysis**: Upload processes through MobileNetV2
- **Results Display**: Shows classification and price estimate
- **Responsive Design**: Full neobrutalism styling with electric blue accents

### Features
- Permission handling for camera/gallery
- Image preview before upload
- Loading states with spinner
- Error handling with alerts
- Mock mode indicator when ML weights not loaded
- Clean reset functionality

## 📋 NEXT STEPS

### High Priority
1. **Add Nearby Centers Map** - Use PostGIS endpoint to show nearby recycling centers
2. **Implement QR Code System** - Generate QR for bookings, scan for verification
3. **Build Booking Flow** - Complete pickup scheduling system
4. **Add Authentication** - User/Recycler login system

### Medium Priority
5. **Price Adjustment UI** - Recycler can modify estimates
6. **Payment Integration** - UPI/Stripe integration
7. **Train ML Model** - Replace mock mode with real weights
8. **Notification System** - Push notifications for pickups

### Polish
9. **Add Animations** - React Native Reanimated for transitions
10. **Error Boundaries** - Better error handling
11. **Offline Support** - Cache data locally
12. **Testing** - Unit and integration tests

## 🔑 API KEYS NEEDED

1. **Supabase** (Database + Auth)
   - Sign up at https://supabase.com
   - Create project and get URL + Key

2. **Geoapify** (Route Optimization)
   - Sign up at https://www.geoapify.com
   - Get API key for route planning

## 📱 TESTING

### Test Photo Upload
1. Start backend: `cd server && uvicorn main:app --reload`
2. Start client: `cd client && npm start`
3. Open app on device/simulator
4. Navigate to "User" tab
5. Tap "📷 CAMERA" or "🖼️ GALLERY"
6. Select/take photo of e-waste
7. Tap "⚡ GET ESTIMATE"
8. View AI classification results

### Test Route Optimization
1. Navigate to "Recycler" tab
2. Tap "OPTIMIZE ROUTE"
3. See optimized path on map

## 🎨 DESIGN SYSTEM

### Components
- **NeoButton**: Primary/Secondary variants with bold shadows
- **Map Integration**: React Native Maps with custom markers
- **Theme Context**: Dark/Light mode support

### Typography
- **Headers**: Font weight 900 (black)
- **Body**: Font weight 700 (bold)
- **All Caps**: Buttons and labels

### Spacing
- Border: 4px black
- Shadow: 8px offset, no blur
- Padding: 24px (6 tailwind units)
- Border Radius: 8px (rounded-lg)

## 💡 TIPS

- For physical device testing, find your computer's IP with `ipconfig` (Windows) or `ifconfig` (Mac/Linux)
- Backend must be accessible on the same network as your mobile device
- Mock mode is active until you train and load ML model weights
- Check console logs for detailed error messages
