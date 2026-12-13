# GotJUNK? FoundUp - Interface Documentation

> **Current direction — planned, not implemented:** AutoPost owns camera capture, media, and perception. The intended intelligent-camera handoff uses image evidence plus spoken or selected user intent to propose GotJunk, Shop, or another registered FoundUp, with user confirmation or correction before dispatch. A confirmed GotJunk report enters a distinct report workflow. The standalone camera, storage, AI, and deployment descriptions below are legacy interfaces and do not establish Mall integration, shared identity, report intake, or production cutover. See [ROADMAP.md](ROADMAP.md) and [PFMALL_MIGRATION_HANDOFF.md](PFMALL_MIGRATION_HANDOFF.md).

## Cloud Run Deployment

**AI Studio Project ID**: `1R_lBYHwMJHOxWjI_HAAx5DU9fqePG9nA`
**Deployment Method**: Google AI Studio → Cloud Run (one-click)
**Runtime**: Node.js (Vite static build)

### Deployment Endpoints

**Production URL**: https://gotjunk-56566376153.us-west1.run.app/
**AI Studio Editor**: https://ai.studio/apps/drive/1R_lBYHwMJHOxWjI_HAAx5DU9fqePG9nA

### Redeployment Process

1. **Local Development**:
   ```bash
   cd modules/foundups/gotjunk/frontend
   npm run dev  # Test changes locally
   npm run build  # Build for production
   ```

2. **AI Studio Redeploy**:
   - Open AI Studio project
   - Upload/sync changed files
   - Click 🚀 → "Redeploy app"
   - Verify at production URL

3. **Alternative: Cloud Run Source Editor**:
   - Edit code in Cloud Run console
   - Click "Save and redeploy"
   - **WARNING**: Will be overwritten by AI Studio redeploy!

## PWA Manifest

**Permissions Required**:
- `camera`: Photo and video capture
- `geolocation`: Location tagging and geo-filtering

**Install Experience**:
- Prompt appears when using HTTPS
- Can be installed on mobile home screen
- Works offline after first visit

### manifest.json
```json
{
  "name": "GotJUNK?",
  "short_name": "GotJUNK",
  "description": "Rapid-capture photo organization with AI",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#3b82f6",
  "icons": [...],
  "permissions": ["camera", "geolocation"]
}
```

## API Integration

### Gemini AI Service

**File**: `frontend/services/geminiService.ts`

**Configuration**:
```typescript
import { GoogleGenAI } from "@google/genai";

const genai = new GoogleGenAI({
  apiKey: import.meta.env.GEMINI_API_KEY_GotJunk
});
```

**Environment Variables**:
```bash
# .env.local (NOT committed)
GEMINI_API_KEY_GotJunk=your_api_key_here
```

**Future API Methods**:
- `analyzeImage(blob: Blob): Promise<ImageAnalysis>`
- `categorizeItem(item: CapturedItem): Promise<Category>`
- `suggestAction(item: CapturedItem): Promise<'keep' | 'delete'>`

### Storage Service

**File**: `frontend/services/storage.ts`

**Methods**:
```typescript
// Save captured item
async saveItem(item: CapturedItem): Promise<void>

// Get all items
async getAllItems(): Promise<CapturedItem[]>

// Update item status
async updateItem(id: string, updates: Partial<CapturedItem>): Promise<void>

// Delete item
async deleteItem(id: string): Promise<void>

// Clear all items
async clearAllItems(): Promise<void>
```

**Storage Backend**: IndexedDB via `localforage`
**Database Name**: `gotjunk-storage`
**Store Name**: `captured-items`

## Data Models

### CapturedItem
```typescript
interface CapturedItem {
  id: string;                          // `item-${timestamp}`
  blob: Blob;                          // Photo/video data
  url: string;                         // ObjectURL for display
  status: ItemStatus;                  // 'review' | 'kept' | 'deleted'
  latitude?: number;                   // GPS latitude
  longitude?: number;                  // GPS longitude
  timestamp?: number;                  // Capture time
  category?: string;                   // AI categorization (future)
  aiSuggestion?: 'keep' | 'delete';    // AI recommendation (future)
}

type ItemStatus = 'review' | 'kept' | 'deleted';
type CaptureMode = 'photo' | 'video';
```

### GeolocationPosition
```typescript
interface GeolocationPosition {
  coords: {
    latitude: number;
    longitude: number;
    accuracy: number;
  };
  timestamp: number;
}
```

## Component APIs

### App Component
```typescript
export const App: React.FC = () => {
  const [reviewItems, setReviewItems] = useState<CapturedItem[]>([]);
  const [keptItems, setKeptItems] = useState<CapturedItem[]>([]);
  const [captureMode, setCaptureMode] = useState<CaptureMode>('photo');

  // Capture handler
  const handleCapture = async (blob: Blob) => { ... }

  // Review decision handler
  const handleReviewDecision = async (
    item: CapturedItem,
    decision: 'keep' | 'delete'
  ) => { ... }
}
```

### ItemReviewer Component
```typescript
interface ItemReviewerProps {
  items: CapturedItem[];
  onDecision: (item: CapturedItem, decision: 'keep' | 'delete') => void;
  captureMode: CaptureMode;
  onCapture: (blob: Blob) => void;
  onModeChange: (mode: CaptureMode) => void;
}
```

### FullscreenGallery Component
```typescript
interface FullscreenGalleryProps {
  items: CapturedItem[];
  isOpen: boolean;
  onClose: () => void;
}
```

## Geo-Filtering Algorithm

**Radius**: 50km
**Formula**: Haversine distance calculation

```typescript
function calculateDistance(
  lat1: number,
  lon1: number,
  lat2: number,
  lon2: number
): number {
  const R = 6371; // Earth radius in km
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(lat1 * Math.PI / 180) *
    Math.cos(lat2 * Math.PI / 180) *
    Math.sin(dLon / 2) * Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c; // Distance in km
}
```

**Filter Logic**:
```typescript
const nearbyItems = allItems.filter(item => {
  if (!item.latitude || !item.longitude) return false;
  const distance = calculateDistance(
    currentLat,
    currentLon,
    item.latitude,
    item.longitude
  );
  return distance <= 50;
});
```

## Build Configuration

### Vite Config
**File**: `frontend/vite.config.ts`

```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['react', 'react-dom'],
          motion: ['framer-motion'],
          ai: ['@google/genai']
        }
      }
    }
  }
});
```

### TypeScript Config
**File**: `frontend/tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "jsx": "react-jsx",
    "strict": true
  }
}
```

## Performance Optimization

### Image Compression
- **Target**: < 1MB per photo
- **Format**: JPEG for photos, WebM for video
- **Quality**: 0.8 (80%)

### IndexedDB Limits
- **Per-item**: 10MB max (enforced by browser)
- **Total storage**: Quota API (typically 50% of disk)

### Lazy Loading
- Gallery images loaded on-demand
- Video thumbnails generated on capture

## Security Considerations

### API Key Management
```bash
# ✅ CORRECT: Environment variable
GEMINI_API_KEY_GotJunk=your_key_here  # In .env.local (gitignored)

# ❌ WRONG: Hardcoded
const apiKey = "<DO_NOT_HARDCODE_API_KEYS>"  # NEVER commit this!
```

### HTTPS Required
- Camera API requires secure context
- Geolocation requires HTTPS or localhost
- Cloud Run provides automatic TLS

### CORS Configuration
```typescript
// Cloud Run allows same-origin by default
// External API calls (Gemini) handled by SDK
```

## Deployment Checklist

- [ ] Set `GEMINI_API_KEY_GotJunk` in Cloud Run environment
- [ ] Test geolocation permissions
- [ ] Test camera permissions
- [ ] Verify HTTPS endpoint
- [ ] Test PWA install prompt
- [ ] Verify offline functionality
- [ ] Test 50km geo-filter accuracy
- [ ] Check IndexedDB quota handling
- [ ] Verify export functionality
- [ ] Load test with 100+ items

## Monitoring & Observability

### Future Enhancements
- **Cloud Run Logs**: Track deployment health
- **Analytics**: Google Analytics 4 integration
- **Error Tracking**: Sentry or similar
- **Performance**: Web Vitals monitoring

## Related Interfaces

- **AI Intelligence**: Could integrate with `modules/ai_intelligence/*/INTERFACE.md`
- **Infrastructure Models**: `modules/infrastructure/models/INTERFACE.md`
- **WSP Framework**: `WSP_framework/src/WSP_11_Interface_Protocol.md`

---

## Shell Embedding (WSP 104)

**Canonical Route**: `/f/gotjunk_001/app` (shell mounts Cloud Run app in iframe)

**Frame Policy**: `Content-Security-Policy: frame-ancestors` allows embedding from FoundUps-owned origins only:
- `https://foundups.com` (production shell - apex)
- `https://*.foundups.com` (production shell - subdomains)
- `https://foundupscom.web.app` (Firebase hosting)
- `https://foundupscom.firebaseapp.com` (Firebase legacy)
- `http://localhost:*` / `https://localhost:*` (development)

**Dockerfile Config**: `frontend/Dockerfile` line 44 sets the frame-ancestors header.

**Deployment Requirement**: After Dockerfile changes, redeploy via:
1. Cloud Build: `gcloud builds submit --config=cloudbuild.yaml`
2. Or AI Studio: Upload changed files → "Redeploy app"

**Verification**: Check `Content-Security-Policy` header after deployment:
```bash
curl -sI https://gotjunk-56566376153.us-west1.run.app/ | grep -i content-security
```

---

**Deployment Status**: POC Complete, ready for Prototype phase
**Last Synced**: 2026-04-12
**Cloud Run URL**: https://gotjunk-56566376153.us-west1.run.app/
**Shell Embed Status**: Dockerfile fix in place; redeploy required for entry_url activation

## Security admission update — 2026-10-10

Liberty Alert POST routes require an actual Firebase ID token in
`Authorization: Bearer …`; missing identity configuration fails closed (503),
missing/invalid token returns 401, exhausted admission returns 429/503, and a
body larger than 1 MiB returns 413. See SECURITY.md for project/origin settings,
replica/edge limits, and emulator validation. Public reads remain public.
Cloud messages now append under the authenticated author UID; thread lifecycle
changes require the creator. Storage uploads use UID paths, and votes/reservations
use dedicated transactions rather than unrestricted whole-document replacement.

## Actual legacy capture storage and migration boundary — 2026-10-12

Historical examples in this file may use stale names. Executable source
`frontend/services/storage.ts` configures `localforage` with database
`got-junk-pwa` and object store `captured_items`. Neither is renamed.
A different browser origin cannot read these captures; an authorized,
origin-local export/import or authentication bridge is necessary.

`src/migration_inventory.py` provides **offline, metadata-only** dry-run
analysis. It accepts no blob, exact location, message or credential fields,
makes no service calls, and emits only counts/conflict reasons and a digest of
opaque idempotency keys. See [MIGRATION_INVENTORY_README.md](MIGRATION_INVENTORY_README.md).
This tool does not establish a verified production provider or cutover.

## GotJunk 2 reversible Mall adapter (`GOTJUNK-REFACTOR-20261211`) — 2026-12-11

- `src/mall_adapter.py`: provides `GotJunkMallAdapter` (`mode = "gotjunk1_fallback"` default, `enable_adapter()`, `rollback_to_legacy()`), `project_public_listings()` delegating to `modules/foundups/pfmall/listing_discovery.py` (#2117 allowlist), `project_owner_items()` / `get_owner_item()` enforcing strict owner and `gotjunk_001` isolation, `OfflineAdapterQueue` with deterministic deduplication and #2119 `plan_inventory()` parity, and `verify_legacy_adapter_equivalence()` across `pfmall.shell_core.resolve_route` and manifest identity.
- `public/member/js/gotjunk-mall-adapter.js`: opt-in member preview adapter (`?adapter=gotjunk2` on `/member/foundup.html?id=gotjunk_001`) defaulting to `gotjunk1_fallback` with 44px touch controls, category filters, owner isolation in synthetic fixture projection, offline queue checks, and one-click rollback restoring the legacy entry fallback.
