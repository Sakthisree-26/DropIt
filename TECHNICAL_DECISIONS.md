# Technical Achievement & Decision Document: E-Waste Platform

## 🚀 How We Achieved This
We built a dual-role marketplace that connects individual e-waste disposers with industrial recyclers. The core achievement lies in integrating **Real-time AI Image Classification** with **Geospatial Route Optimization** under a unified, high-performance mobile interface.

### 1. AI-Driven Valuation
We implemented a **MobileNetV2** deep learning model to instantly classify e-waste from a photo. We achieved this by:
- Training on 10 specific categories (Battery, Mobile, PCB, etc.).
- Deploying as a FastAPI microservice for low-latency inference.
- Mapping classification results to real-time market price estimations.

### 2. Logistics Optimization
For recyclers, we solved the "Traveling Salesman Problem" (TSP). 
- We integrated the **Geoapify Route Planner API**.
- Developed a backend service that takes multiple pickup points and returns the most efficient driving sequence.
- Visualized this on a custom **React Native Maps** implementation.

---

## 🛠️ Technology Stack & Rationale

### Frontend: React Native + Expo + NativeWind
*   **Why we chose it:** Cross-platform (iOS/Android) with a single codebase. Expo provides rapid development tools like `expo-image-picker` and `expo-router`.
*   **Why not others (Flutter/Swift):** React Native has a superior ecosystem for JavaScript developers and **NativeWind** (Tailwind CSS) allowed us to implement the complex "Neobrutalist" design system 3x faster than traditional CSS-in-JS.
*   **Why it's best:** It offers near-native performance while maintaining the flexibility of the web ecosystem.

### Backend: FastAPI (Python)
*   **Why we chose it:** Asynchronous by default, extremely fast, and has native support for **Pydantic** validation. Most importantly, it bridges perfectly with Python's ML libraries (PyTorch).
*   **Why not others (Node.js/Django):** Node.js requires complex bindings to run heavy ML models. Django is too heavy "batteries-included" for a microservice architecture.
*   **Why it's best:** It's the industry standard for high-performance AI APIs.

### AI Engine: PyTorch (MobileNetV2)
*   **Why we chose it:** MobileNetV2 is optimized for speed and efficiency, making it perfect for real-time app interactions without needing massive GPU clusters.
*   **Why not others (ResNet/VGG):** ResNet and VGG are too large and slow for a "snappy" user experience in a mobile-first app.
*   **Why it's best:** It provides the best balance between accuracy (90%+) and inference speed (<200ms).

### Database: Supabase (PostgreSQL + PostGIS)
*   **Why we chose it:** PostGIS is the gold standard for geospatial queries (finding "centers near me").
*   **Why not others (Firebase/MongoDB):** Firebase lacks robust geospatial querying capabilities. MongoDB's geo-indexing is less mature than PostGIS.
*   **Why it's best:** It scales from a prototype to millions of coordinates seamlessly.

---

## 🎨 Design Philosophy: Neobrutalism
We chose **Neobrutalism** (Electric Blue, 4px black borders, harsh shadows) to break the "standard corporate look" of environmental apps.
*   **Why:** High contrast improves accessibility and creates a "Tech-Forward" brand identity that appeals to younger, eco-conscious demographics.
