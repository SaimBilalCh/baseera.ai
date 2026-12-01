# Frontend Documentation

## 1. Overview
Next.js 16 (App Router) frontend with TypeScript and Tailwind CSS v4. Serves as the user interface for submitting videos, viewing analysis results, and managing saved reports.

## 2. Application Structure

### Pages
| Page | Route | Purpose |
|------|-------|---------|
| Home | `/` | Landing page with hero, features, footer |
| Login | `/login` | Email/password + Google OAuth |
| Sign Up | `/signup` | Email/password registration |
| Analyze | `/analyze` | Core analysis page — URL/file input, analysis selection |
| Results | `/results` | Display analysis results |
| Dashboard | `/dashboard` | Saved reports overview with analytics |
| Saved Report | `/saved/[jobId]` | Individual saved report view |
| How It Works | `/how-it-works` | Explanation of system capabilities |
| Contact | `/contact` | Contact form (placeholder) |

### Components
| Component | Purpose |
|-----------|---------|
| Navbar | Navigation bar with auth state |
| Hero | Landing page hero section |
| Features | Feature cards grid |
| Footer | Page footer |
| GoogleSignIn | Google OAuth button |
| Providers | Context providers wrapper |
| AuthProvider | FastAPI session state and Google OAuth token handling |
| ExplanationModal | Full-screen explanation viewer with keyframes |
| FactCheckSection | Fact-verification results display |
| ReportTemplate | PDF document template |
| StatusGrid | Pipeline status checks display |
| ConfirmationModal | Unsaved changes guard |

## 3. Core User Flow

### Analysis Workflow
1. **Select analysis type**: Overall | Visual | Audio | Fact Check (toggle cards)
2. **Choose input mode**: URL paste OR File upload (drag-and-drop)
3. **Submit**: Click "Analyze" button
4. **Progress**: WebSocket streams real-time updates (progress bar, stage checklist, thumbnail)
5. **Results**: Auto-redirect to /results page on completion

### Results Display
- Overall Assessment card with verdict and explanation
- Module Breakdown grid (Visual, Audio, Fact Check)
- Status Grid (3 pipeline checks)
- Forensic Explanation section with keyframe images
- Fact Verification details (if applicable)
- Actions: Save Analysis, Download PDF, Navigate away

### Dashboard
- Total saved reports count
- Deepfakes identified count
- Activity chart (Recharts AreaChart)
- Recent reports list with view/delete

## 4. State Management
- **React Context**: Auth state (user, loading)
- **Component-local useState**: All UI state
- **localStorage**: Passes analysis report from Analyze to Results page (`latest_report` key)
- **URL params**: jobId for saved report pages

## 5. API Integration
- All backend calls target `http://127.0.0.1:8000` (hardcoded)
- WebSocket connection for real-time progress (auto-reconnect up to 5 times)
- Dynamic imports for PDF generation (@react-pdf/renderer)

## 6. Design System
- **Color theme**: Indigo/lavender palette via CSS custom properties
- **Styling**: Tailwind CSS v4 utility-first classes
- **Font**: Sofia Pro (16 weights, local OTF)
- **Glassmorphism**: backdrop-blur, semi-transparent backgrounds

## 7. Responsive Behavior
- Mobile-first design
- Responsive grid layouts
- Adaptive navigation (hamburger menu on mobile)
