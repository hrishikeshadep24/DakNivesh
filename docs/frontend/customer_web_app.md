# Dak Nivesh Customer-Facing Web Frontend Documentation

Version: `1.0.0`  
Frontend Technology: `React 19 + TypeScript + Vite 8`  
Styling: `Custom accessible semantic CSS (Indian Postal Theme)`  
API Connection: `REST HTTP client connecting to Dak Nivesh API (default: http://127.0.0.1:8000)`

---

## 1. Frontend Architecture

The Dak Nivesh web frontend is a single-page application (SPA) created with **React 19**, **TypeScript**, and **Vite**. It provides a citizen-safe, accessible, and responsive interface for postal investment recommendations.

```
frontend/
├── index.html               # Entry HTML with meta description & title
├── package.json             # React, TypeScript, Vite configuration
├── tsconfig.json            # Strict TypeScript configuration
├── src/
│   ├── App.tsx              # Main application router and state controller
│   ├── App.css              # Indian Post Office theme & responsive styles
│   ├── main.tsx             # React entry point
│   └── services/
│       └── api.ts           # Strongly typed API service client & models
└── dist/                    # Compiled production build
```

---

## 2. Integrated API Endpoints

The web frontend communicates with the backend HTTP API server via [`frontend/src/services/api.ts`](../../frontend/src/services/api.ts):

| Backend Endpoint | Frontend Consumer | Purpose |
|---|---|---|
| `GET /api/health` | `api.checkHealth()` | Confirms backend server and catalog health |
| `GET /api/policy` | `api.getPolicyMetadata()` | Displays verified policy dates and parameter counts |
| `GET /api/schemes` | `api.listSchemes()` | Renders searchable cards for all 27 canonical schemes |
| `GET /api/schemes/{scheme_id}` | `api.getSchemeDetails()` | Displays modal popup with interest rate, tenure, and lock-in |
| `POST /api/recommend` | `api.getRecommendation()` | Submits citizen inputs and renders `CustomerRecommendationView` |

---

## 3. Key Pages & Components

### 1. Landing Page (`LANDING`)
- **Headline**: *"Find the Sovereign Postal Scheme That Fits Your Life Goals"*
- **Primary Call to Action**: *"Get My Recommendation →"*
- **Secondary Call to Action**: *"Explore All 27 Schemes"*
- **Trust Indicators**:
  - 100% Sovereign Guarantee (Consolidated Fund of India)
  - Gazette Policy-Aware (Ministry of Finance notifications)
  - Transparent Rationales (explainable drivers and trade-offs)
  - Zero Research Telemetry (pure citizen safety)

### 2. Progressive Citizen Questionnaire (`QUESTIONNAIRE`)
- **Step 1 (Demographics)**: Age in completed years, gender, resident status (Resident Indian vs NRI), residential area (urban vs rural branch), income tax payer status, and optional girl child age.
- **Step 2 (Goals & Horizon)**: Primary financial goal (Regular Income, Child Education, Tax Saving, Retirement, Wealth Growth, Emergency, etc.), target investment horizon, investable amount in INR, liquidity requirement, and payout preference.
- **Step 3 (Priorities)**: Interactive priority sliders (0 to 100) for Capital Safety, Yield, Section 80C Tax Benefits, Regular Income, and Premature Liquidity.

### 3. Recommendation Results (`RESULT`)
- **Primary Recommendation Dominance**:
  - Visually dominates the view with a distinct border and badge.
  - Displays scheme name, match score %, summary headline, key characteristics (interest rate, statutory tenure, payout frequency, 80C tax status, sovereign guarantee), positive drivers, and important trade-offs.
  - Confirms statutory eligibility under Government of India rules.
- **Secondary Alternatives Section**:
  - Clearly labeled *"Other options to consider"*.
  - Explicitly states why each alternative ranked behind the primary recommendation.
- **Progressive Disclosure (`NEED_MORE_INFO`)**:
  - Displays missing questions required to unlock definitive recommendations.
  - Allows the citizen to jump directly back to the questionnaire.
- **No Match State (`NO_MATCH`)**:
  - Transparently explains why no scheme met statutory eligibility (e.g. NRI restrictions) with actionable next steps.

### 4. Scheme Explorer (`SCHEMES`)
- Lists all 27 canonical postal savings schemes and insurance policies.
- Real-time client-side search filtering by scheme name.
- Interactive modal displaying detailed statutory attributes, current interest rates, and withdrawal rules.

### 5. Policy & Gazette Information (`POLICY`)
- Displays catalog online status, active Gazette date, number of active schemes, and verified parameters.
- Confirms production recommendation strategy (`BASELINE_WEIGHTED` + `DIRECT_TOPSIS`).

---

## 4. How to Install and Run Locally

### Step 1: Start the Backend API Server
In a terminal at the project root:
```powershell
python scripts/run_api_server.py --port 8000
```
*(The API will be available at `http://127.0.0.1:8000`)*

### Step 2: Start the Frontend Development Server
In a second terminal:
```powershell
cd frontend
npm run dev
```
*(The web application will open at `http://localhost:5173`)*

### Environment Configuration
The frontend connects by default to `http://127.0.0.1:8000`. To override this for production or staging deployments, create a `.env` file in the `frontend/` directory:
```env
VITE_API_BASE_URL=http://your-backend-host:8000
```

---

## 5. Building for Production

```powershell
cd frontend
npm run build
```
Compiled static assets are generated in `frontend/dist/`.
