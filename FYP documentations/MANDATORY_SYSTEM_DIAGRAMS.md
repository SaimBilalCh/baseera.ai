# Baseera AI — Mandatory Software Engineering Diagrams

This document contains the ten required software engineering diagrams for the implemented Baseera AI system. Diagram source files are also stored in `diagrams/` for maintainability. The diagrams distinguish implemented behavior from unverified deployment details.

## 1. Overall System Flow Diagram

### Purpose
Shows the implemented user journey from authentication through URL/upload processing, model analysis, result delivery, and optional report export. The compact portrait layout keeps the decision branches, parallel visual models, background audio, and output choices close together. Source: [01_system_flow.puml](diagrams/01_system_flow.puml).

```plantuml
@startuml
title Baseera AI - System Flow
skinparam shadowing false
skinparam dpi 100
skinparam nodesep 0.2
skinparam ranksep 0.2
skinparam activity {
  FontSize 9
  Padding 1
  Margin 1
}

start
:Open analysis page;\nsign in if prompted;\nsubmit URL or file;
if (URL input?) then (URL)
  :Fetch via yt-dlp;\nextract metadata;
else (Upload)
  :Store uploaded video;
endif

if (Media readable?) then (yes)
  :Preprocess video;\nextract frames and audio;
else (no)
  :Return fetch / media error;
  stop
endif

fork
  :Deepfake visual detection;
fork again
  :AI-generated visual detection;
fork again
  :Run audio model in background;\npublish result via WebSocket;
  detach
end fork

if (Fact-check requested?) then (yes)
  :Transcribe speech;\nsearch and verify claims;
endif

:Fuse results;\ngenerate explanations;\npresent report + progress;
if (Save report?) then (yes)
  :Persist report in PostgreSQL;
endif
if (PDF requested?) then (yes)
  :Generate downloadable PDF\nin frontend;
endif
stop
@enduml
```

## 2. Development Lifecycle Gantt Chart

### Purpose
Shows the six supplied project phases on a monthly timeline. AI model and web application development overlap. Source: [02_development_timeline.puml](diagrams/02_development_timeline.puml).

```plantuml
@startgantt
title Baseera AI Project Milestones (Nov 2025 - Nov 2026)
printscale monthly
Project starts the 1st of November 2025
-- Phase 1: Project Proposal and Research --
[Proposal and research] starts 2025-11-01 and ends 2026-01-31
[Proposal and research] is colored in LightBlue
-- Phase 2: Requirements and System Design --
[Requirements and design] starts 2026-02-01 and ends 2026-04-30
[Requirements and design] is colored in LightGreen
-- Phase 3: AI Model Development --
[AI model development] starts 2026-03-01 and ends 2026-07-31
[AI model development] is colored in Plum
-- Phase 4: Web Application Development --
[Web application] starts 2026-03-01 and ends 2026-09-30
[Web application] is colored in Khaki
-- Phase 5: Integration and Testing --
[Integration and testing] starts 2026-09-01 and ends 2026-10-31
[Integration and testing] is colored in LightSalmon
-- Phase 6: Documentation and Final Defence --
[Documentation and defence] starts 2026-10-01 and ends 2026-11-30
[Documentation and defence] is colored in LightSteelBlue
@endgantt
```

![Baseera AI project milestone timeline](diagrams/02_development_timeline.svg)

## 3. UML Use Case Diagram

### Purpose
This is an actual UML 2.x use-case diagram expressed in PlantUML. Its source is also maintained separately in [03_use_case.puml](diagrams/03_use_case.puml).

```plantuml
@startuml
title Baseera AI - UML Use Case Diagram
left to right direction
skinparam shadowing false
skinparam actorStyle awesome

actor "Guest User" as Guest
actor "Authenticated User" as User
actor "Google OAuth" as Google
actor "Deepgram" as Deepgram
actor "Groq LLM" as Groq
actor "SerpApi" as Serp

rectangle "Baseera AI System" {
  usecase "Register" as Register
  usecase "Login" as Login
  usecase "Authenticate with Google" as OAuth
  usecase "Submit video URL" as URL
  usecase "Upload video file" as Upload
  usecase "Initiate analysis" as Analyze
  usecase "View analysis results" as View
  usecase "View AI-generated explanation" as Explanation
  usecase "Save report" as Save
  usecase "View previous reports" as Previous
  usecase "Delete report" as Delete
  usecase "Download PDF report" as PDF
  usecase "Submit system review" as Review
  usecase "Transcribe audio" as Transcribe
  usecase "Verify factual claims" as FactCheck
}

Guest -- Register
Guest -- Login
Guest -- OAuth
User -- URL
User -- Upload
User -- Analyze
User -- View
User -- Explanation
User -- Save
User -- Previous
User -- Delete
User -- PDF
User -- Review
Google -- OAuth
Analyze ..> Transcribe : <<include>> when audio/fact-check
Analyze ..> FactCheck : <<include>> when fact-check selected
Deepgram -- Transcribe
Groq -- FactCheck
Serp -- FactCheck
URL .> Analyze : <<include>>
Upload .> Analyze : <<include>>
Save .> Previous : <<extend>>
@enduml
```

## 4. 4+1 Architectural View Model

### Combined Overview

![Baseera AI 4+1 architectural view model](diagrams/four_plus_one_overview.svg)

Source: [four_plus_one_overview.puml](diagrams/four_plus_one_overview.puml).

### Logical View
```plantuml
@startuml
title Baseera AI - 4+1 Logical View
package "Application Domain" {
  class User
  class Job
  class SavedReport
  class Review
}
package "Analysis Domain" {
  class VideoIngestion
  class Preprocessing
  class DeepfakeAnalysis
  class AIGeneratedAnalysis
  class AudioAuthenticity
  class ResultFusion
  class Explainability
  class FactVerification
  class ReportGeneration
}
User "1" -- "0..*" Job
Job "1" -- "0..1" SavedReport
User "1" -- "0..*" Review
VideoIngestion --> Preprocessing
Preprocessing --> DeepfakeAnalysis
Preprocessing --> AIGeneratedAnalysis
Preprocessing --> AudioAuthenticity
DeepfakeAnalysis --> ResultFusion
AIGeneratedAnalysis --> ResultFusion
AudioAuthenticity --> ResultFusion
FactVerification --> ReportGeneration
ResultFusion --> Explainability
Explainability --> ReportGeneration
@enduml
```

Source: [four_plus_one_logical.puml](diagrams/four_plus_one_logical.puml)

### Development View
```plantuml
@startuml
title Baseera AI - 4+1 Development View
package "frontend/src" {
  component "app pages" as Pages
  component "components" as Components
  component "lib/api.ts" as APIClient
  component "AuthProvider" as AuthProvider
}
package "backend/app" {
  component "main.py API" as Main
  component "core" as Core
  component "detection_pipeline" as Detection
  component "services" as Services
  component "utils" as Utils
}
database "PostgreSQL" as DB
Pages --> Components
Components --> AuthProvider
Pages --> APIClient
APIClient --> Main
Main --> Core
Main --> Detection
Main --> Services
Main --> Utils
Core --> DB
@enduml
```

Source: [four_plus_one_development.puml](diagrams/four_plus_one_development.puml)

### Process View
```plantuml
@startuml
title Baseera AI - 4+1 Process View
actor User
participant "Next.js Frontend" as UI
participant "FastAPI API" as API
participant "WebSocket Manager" as WS
participant "Visual Pipeline" as Vis
participant "Audio Task" as Aud
participant "Fact-Check Task" as FC
database "PostgreSQL" as DB
User -> UI : Submit URL or file
UI -> API : POST /analyze or /analyze-upload
API -> DB : Create processing Job
API -> WS : Initialize progress
WS --> UI : Progress snapshot/events
API -> Vis : Execute visual inference
par
  Vis --> API : Deepfake and AI scores
else
  Aud -> WS : Publish audio_state/audio_result
end
opt Fact-check selected
  API -> FC : Transcribe and verify claims
  FC --> API : Claims and evidence
end
API -> API : Fuse results and explain
API -> DB : Update or save report
API --> UI : AnalysisReport JSON
UI --> User : Display report
@enduml
```

Source: [four_plus_one_process.puml](diagrams/four_plus_one_process.puml)

### Physical View
```plantuml
@startuml
title Baseera AI - 4+1 Physical/Deployment View
node "User Device" {
  artifact "Web Browser" as Browser
}
node "Verified Development Host" {
  node "Frontend :3000" {
    artifact "Next.js 16" as Frontend
  }
  node "Backend :8000" {
    artifact "FastAPI/Uvicorn" as Backend
    artifact "PyTorch model weights" as Models
    artifact "ONNX audio model" as AudioModel
    artifact "Local uploads" as Uploads
  }
  database "PostgreSQL :5432" as DB
}
cloud "Google OAuth" as Google
cloud "Deepgram API" as Deepgram
cloud "Groq API" as Groq
cloud "SerpApi" as Serp
Browser -- Frontend : HTTP
Browser -- Backend : HTTP / WebSocket
Frontend -- Backend : JSON/HTTP
Backend -- Models
Backend -- AudioModel
Backend -- Uploads
Backend -- DB : asyncpg/TCP
Backend -- Google : HTTPS
Backend -- Deepgram : HTTPS
Backend -- Groq : HTTPS
Backend -- Serp : HTTPS
@enduml
```

Source: [four_plus_one_physical.puml](diagrams/four_plus_one_physical.puml)

**Deployment status:** frontend/backend/PostgreSQL and external API use are established; production hosting nodes, domain, TLS termination, and container orchestration are unverified.

### +1 Scenario View
An authenticated user submits a URL. The Next.js page calls `/analyze`, FastAPI creates a `Job`, downloads and preprocesses the video, runs visual detectors and optional audio/fact-check tasks, aggregates the report, publishes WebSocket progress, stores an optional saved report in PostgreSQL, and returns the report for `/results`.

```plantuml
@startuml
title Baseera AI - 4+1 +1 Scenario: Video Analysis
actor User
participant "Next.js" as UI
participant "FastAPI" as API
participant "Video Pipeline" as Pipeline
participant "Detectors" as Detectors
participant "Fact-Check" as Fact
participant "Explainability" as Explain
database "PostgreSQL" as DB
User -> UI : Submit social-media video
UI -> API : POST /analyze
API -> DB : Create Job
API -> Pipeline : Fetch, preprocess, sample frames
API -> Detectors : Run visual and optional audio analysis
Detectors --> API : Scores and flags
opt Fact-check requested
  API -> Fact : Transcribe and verify claims
  Fact --> API : Evidence-backed claims
end
API -> Explain : Generate heatmaps and explanation
Explain --> API : Explainability assets
API -> DB : Update Job / optionally save report
API --> UI : AnalysisReport
UI --> User : Results and PDF option
@enduml
```

Source: [four_plus_one_scenario.puml](diagrams/four_plus_one_scenario.puml)

## 5. UML Class Diagram

![Baseera AI UML class diagram](diagrams/12_class_diagram.svg)

Source: [12_class_diagram.puml](diagrams/12_class_diagram.puml).

The diagram groups implemented ORM, API contract, detector-plugin, and fact-verification types. Multiplicities reflect nullable user IDs and the unique `saved_reports.job_id`; compositions show nested response data, while the dashed fact-check link represents the optional JSON payload. User, job, and report associations use application-level identifiers; the ORM does not declare corresponding foreign-key constraints.

## 6. UML Activity Diagram

Source: [06_activity.puml](diagrams/06_activity.puml)

```plantuml
@startuml
title Baseera AI - UML Activity Diagram
|User|
start
:Submit URL or file;
|Frontend|
if (Authenticated?) then (no)
  :Open login flow;
  stop
else (yes)
endif
|FastAPI|
:Validate request and analyses;
if (Input valid?) then (no)
  :Return validation or download error;
  stop
else (yes)
endif
:Fetch or store video;
if (Duration <= 60 seconds?) then (no)
  :Return duration error;
  stop
else (yes)
endif
:Extract frames and audio;
if (Evidence available?) then (no)
  :Mark result inconclusive;
else (yes)
  fork
    :Run deepfake and AI-generated visual detection;
  fork again
    :Run Spectra-AASIST3 audio detection;
  fork again
    if (Fact-check requested?) then (yes)
      :Transcribe, extract claims, search evidence, verify;
    else (no)
      :Skip fact-check;
    endif
  end fork
endif
:Fuse scores and apply gates;
:Generate explanation and heatmaps;
:Aggregate report;
|Frontend|
:Display report;
if (PDF requested?) then (yes)
  :Generate downloadable PDF;
else (no)
endif
if (Save report?) then (yes)
  |Database|
  :Persist SavedReport;
endif
|Frontend|
stop
@enduml
```

## 7. UML Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant UI as Next.js Frontend
    participant Auth as FastAPI Auth
    participant API as FastAPI API
    participant WS as WebSocket Manager
    participant DL as yt-dlp
    participant PP as Video Pipeline
    participant DF as Deepfake Detector
    participant AI as AI Detector
    participant AU as Audio Detector
    participant FC as Fact-Check Pipeline
    participant DB as PostgreSQL
    participant PDF as React PDF

    User->>UI: Submit URL/file
    UI->>Auth: Authorization/cookie or bearer token
    Auth-->>UI: Authenticated uid
    UI->>API: POST /analyze or /analyze-upload
    API->>DB: Insert processing Job
    API->>WS: Initialize progress key
    WS-->>UI: Progress snapshot/events
    alt URL submission
        API->>DL: fetch_video(url)
        DL-->>API: Video, metadata, thumbnail
    else File submission
        API-->>API: Persist temporary upload
    end
    API->>PP: Preprocess and extract frames/audio
    par Visual inference
        API->>DF: Predict deepfake probability
        DF-->>API: Score, confidence, frames
        API->>AI: Predict AI-generated probability
        AI-->>API: Score, confidence
    and Background audio inference
        API->>AU: Analyze audio windows
        AU-->>WS: audio_state/audio_result
    and Optional fact check
        opt Analyses include fact_check or overall
            API->>FC: Transcribe and verify claims
            FC-->>API: Claims and evidence
        end
    end
    API-->>API: Fuse results and generate explanation
    API->>DB: Update/report state
    API-->>UI: AnalysisReport JSON
    UI-->>User: Display results
    opt Save report
        UI->>API: POST /save-report
        API->>DB: Insert or update SavedReport
    end
    opt Download PDF
        UI->>PDF: Render ReportTemplate
        PDF-->>User: Download PDF
    end
```

## 8. UML Component Diagram

![Baseera AI UML component diagram](diagrams/08_component.svg)

Source: [08_component.puml](diagrams/08_component.puml).

The diagram follows the reference's user-to-frontend-to-API flow, then shows Baseera's authentication, ingestion, analysis, fact-check, and WebSocket components alongside the actual detector models, external providers, PostgreSQL, and local upload storage.

## 9. UML Deployment Diagram

Source: [09_deployment.puml](diagrams/09_deployment.puml)

```plantuml
@startuml
title Baseera AI - UML Deployment Diagram
node "User Device" as Device {
  node "Web Browser" as Browser {
    artifact "Next.js application" as Frontend
  }
}
node "Verified Development Host" as Host {
  node "Frontend Host\nlocalhost:3000" as FrontendHost
  node "Application Server\nlocalhost:8000" as Server {
    node "Python / FastAPI / Uvicorn" as Runtime {
      artifact "app/main.py" as API
      artifact "PyTorch weights" as Models
      artifact "ONNX audio model" as AudioModel
    }
  }
  node "Database Server\nlocalhost:5432" as DBServer {
    database "PostgreSQL" as PostgreSQL
  }
  artifact "data/uploads" as Uploads
}
cloud "Google OAuth" as Google
cloud "Deepgram API" as Deepgram
cloud "Groq API" as Groq
cloud "SerpApi" as Serp
Browser -- FrontendHost : HTTP
Browser -- Server : HTTP / WebSocket
FrontendHost -- Server : HTTP/JSON
Runtime -- Models
Runtime -- AudioModel
Runtime -- Uploads
Server -- PostgreSQL : asyncpg/TCP
Runtime -- Google : HTTPS
Runtime -- Deepgram : HTTPS
Runtime -- Groq : HTTPS
Runtime -- Serp : HTTPS
@enduml
```

No Docker, Kubernetes, reverse proxy, domain, TLS, managed database, or cloud deployment topology is established by the repository. The diagram therefore marks these as unverified and retains the verified local development topology.

## 10. Entity Relationship Diagram

![Baseera AI database entity relationship diagram](diagrams/13_erd.svg)

Source: [13_erd.puml](diagrams/13_erd.puml).

The diagram reflects the four SQLAlchemy tables and their implemented columns. Dashed connectors indicate application-level relationships only: `user_id` values refer to `users.uid`, and `saved_reports.job_id` logically refers to `jobs.job_id`. The ORM declares no formal foreign-key constraints.

## Validation Status

Validated on 2026-11-30 with Mermaid CLI and PlantUML 1.2025.3; the class, component, and ERD diagrams were additionally rendered and checked on 2026-12-01. The compact system-flow PlantUML source was also rendered and checked to fit a landscape page layout.

- Mermaid: all Mermaid chart blocks in the Markdown document rendered successfully into SVG outputs.
- PlantUML: UML-oriented source files, including the class and ERD diagrams, passed `-checkonly` and rendered successfully to SVG.
- UML class diagram: PlantUML source passed validation and rendered to SVG.
- System flow: PlantUML activity flow, compact left-to-right two-row layout.
- UML use case: PlantUML
- 4+1 logical/development/process/physical/scenario views: PlantUML
- UML activity: PlantUML
- UML component: PlantUML
- UML deployment: PlantUML

PlantUML is used for UML class and ERD notation; Mermaid remains available for the Gantt, sequence, and supplementary ERD sources.
