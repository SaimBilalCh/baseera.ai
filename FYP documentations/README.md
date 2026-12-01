# Baseera AI — FYP Documentation Index

**Project:** Deepfake Detection and Explainability System for Social Media Videos
**Last Updated:** 2026-12-01

---

## System Documentation

| # | Document | Description |
|---|----------|-------------|
| 14 | [System Architecture](14_System_Architecture.md) | Overall architecture, technology stack, design patterns |
| 15 | [Backend API Documentation](15_Backend_API_Documentation.md) | REST endpoints, WebSocket protocol, error handling |
| 16 | [Frontend Documentation](16_Frontend_Documentation.md) | Pages, components, user flow, state management |
| 17 | [Database Schema](17_Database_ERD_and_Schema.md) | Tables, columns, relationships, indexes |
| 18 | [Security and Privacy](18_Security_and_Privacy.md) | Implemented measures, gaps, privacy considerations |
| 19 | [Deployment and Infrastructure](19_Deployment_and_Infrastructure.md) | Local setup, environment, model files, requirements |

---

## Module Documentation

| # | Document | Description |
|---|----------|-------------|
| 01 | [AI-Generated Visual Detection](01_AI_Generated_Visual_Detection.md) | DINOv2 ViT-B/14 + logistic regression, full-frame analysis |
| 02 | [Deepfake Visual Detection](02_Deepfake_Visual_Detection.md) | DINOv2 ViT-S/14 face-crop analysis, three-level gate evaluation |
| 03 | [Audio Deepfake Detection](03_Audio_Deepfake_Detection.md) | Spectra-AASIST3 ONNX, windowed scoring, cross-modal fusion |
| 04 | [Speech Transcription](04_Speech_Transcription.md) | Deepgram Nova-3 API (experimental, retained for fact-checking only) |
| 05 | [Fact Checking](05_Fact_Checking.md) | 5-stage pipeline: transcription, claim extraction, search, verification |
| 06 | [Explainability](06_Explainability.md) | Grad-CAM heatmaps, keyframe evidence, diagnostic findings |

---

## Dataset Documentation

| # | Document | Description |
|---|----------|-------------|
| 07 | [Dataset Documentation](07_Dataset_Documentation.md) | All datasets, splits, composition, quality issues, master split |

---

## Model Documentation

| # | Document | Description |
|---|----------|-------------|
| 08 | [Preprocessing Pipeline](08_Preprocessing_Pipeline.md) | Complete video-to-model-input pipeline with all parameters |
| 09 | [Training Methodology](09_Training_Methodology.md) | Transfer learning, two-stage training, optimizer settings |
| 10 | [Artifacts and Feature Learning](10_Artifacts_and_Feature_Learning.md) | What the models learn, Grad-CAM findings, feature types |

---

## Experiment Documentation

| # | Document | Description |
|---|----------|-------------|
| 11 | [Problems Encountered and Solutions](11_Problems_Encountered_and_Solutions.md) | 11 documented problems with investigation and decisions |
| 12 | [Model Experiments and Evolution](12_Model_Experiments_and_Evolution.md) | 15+ chronological experiments with configs, results, decisions |

---

## Evaluation

| # | Document | Description |
|---|----------|-------------|
| 13 | [Final Model Evaluation](13_Final_Model_Evaluation.md) | Internal test, external held-out, per-source metrics, fusion |

---

## Requirements and Meta

| # | Document | Description |
|---|----------|-------------|
| 20 | [Functional and Non-Functional Requirements](20_Functional_and_NonFunctional_Requirements.md) | FR-01 to FR-11, NFR-01 to NFR-08 |
| 21 | [Constraints and Assumptions](21_Constraints_and_Assumptions.md) | Computational, dataset, model, deployment constraints |
| 22 | [Limitations and Future Work](22_Limitations_and_Future_Work.md) | Current limitations and future improvement directions |
| 23 | [Implementation Traceability](23_Implementation_Traceability.md) | Requirements-to-code traceability matrix |
| 24 | [Glossary](24_Glossary.md) | Technical terms with definitions (A-Y) |

---

## Diagram Sources

The consolidated [Mandatory System Diagrams](MANDATORY_SYSTEM_DIAGRAMS.md) document contains all ten required diagrams: system flow, development Gantt chart, use-case, 4+1 views, class, activity, sequence, component, deployment, and ERD.

Notation validation was completed on 2026-11-30:
- Mermaid diagram blocks rendered successfully with Mermaid CLI.
- PlantUML Gantt, system flow, UML use case, class, ERD, activity, component, deployment, and 4+1 sources rendered successfully with PlantUML 1.2025.3.
- Class, component, and ERD sources and SVGs were revalidated on 2026-12-01.
- Compact system-flow source and SVG were revalidated after the latest layout update (532 × 1150 px).

All source diagram files are in the [`diagrams/`](diagrams/) directory.

### Module Diagrams

| File | Type | Description |
|------|------|-------------|
| [01_ai_detector_activity.mmd](diagrams/01_ai_detector_activity.mmd) | Flowchart | AI content detection pipeline flow |
| [02_ai_detector_sequence.mmd](diagrams/02_ai_detector_sequence.mmd) | Sequence | AI detector request/response cycle |
| [03_deepfake_detector_activity.mmd](diagrams/03_deepfake_detector_activity.mmd) | Flowchart | Deepfake detection end-to-end flow |
| [04_deepfake_detector_sequence.mmd](diagrams/04_deepfake_detector_sequence.mmd) | Sequence | Deepfake detection with WebSocket progress |
| [05_audio_detector_sequence.mmd](diagrams/05_audio_detector_sequence.mmd) | Sequence | Audio detection processing pipeline |
| [06_fact_check_sequence.mmd](diagrams/06_fact_check_sequence.mmd) | Sequence | 5-stage fact-check pipeline |
| [07_explainability_flow.mmd](diagrams/07_explainability_flow.mmd) | Flowchart | Grad-CAM explainability generation |
| [08_preprocessing_flow.mmd](diagrams/08_preprocessing_flow.mmd) | Flowchart | Detailed preprocessing pipeline |

### System Diagrams

| File | Type | Description |
|------|------|-------------|
| [01_system_flow.puml](diagrams/01_system_flow.puml) | PlantUML Activity | Compact, single-page system flow |
| [02_development_timeline.puml](diagrams/02_development_timeline.puml) | PlantUML Gantt | Six-phase project timeline |
| [08_component.puml](diagrams/08_component.puml) | PlantUML Component | Frontend, API, services, models, and integrations |
| [four_plus_one_overview.puml](diagrams/four_plus_one_overview.puml) | PlantUML Overview | Combined 4+1 architectural views |
| [09_system_architecture.mmd](diagrams/09_system_architecture.mmd) | Graph | High-level system architecture |
| [10_system_data_flow.mmd](diagrams/10_system_data_flow.mmd) | Flowchart | Data flow through the system |
| [11_system_sequence.mmd](diagrams/11_system_sequence.mmd) | Sequence | Complete analysis sequence diagram |
| [12_class_diagram.puml](diagrams/12_class_diagram.puml) | PlantUML Class | Packaged system class diagram |
| [13_erd.puml](diagrams/13_erd.puml) | PlantUML ERD | Database tables and logical relationships |
| [13_erd.mmd](diagrams/13_erd.mmd) | Mermaid ER | Supplementary ERD source |
| [14_component_diagram.mmd](diagrams/14_component_diagram.mmd) | Graph | Supplementary system topology |
| [15_deployment_diagram.mmd](diagrams/15_deployment_diagram.mmd) | Graph | Deployment infrastructure |
| [16_user_activity.mmd](diagrams/16_user_activity.mmd) | Flowchart | User activity flow |
| [17_analysis_workflow.mmd](diagrams/17_analysis_workflow.mmd) | Flowchart | End-to-end analysis workflow |
| [18_model_inference.mmd](diagrams/18_model_inference.mmd) | Flowchart | Model inference and fusion workflow |
| [19_result_aggregation.mmd](diagrams/19_result_aggregation.mmd) | Flowchart | Result aggregation and verdict logic |
| [20_training_evolution.mmd](diagrams/20_training_evolution.mmd) | Flowchart | Model experiment evolution timeline |

---

## Documentation Audit

| # | Document | Description |
|---|----------|-------------|
| — | [Documentation Audit](DOCUMENTATION_AUDIT.md) | Files created, metrics verified, unresolved items |

---

## Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | Implemented and deployed |
| ⚠️ | Experimented but not deployed |
| ❌ | Attempted and reverted/rejected |
| 🔮 | Planned / future work |

---

## Status Summary

- **Deepfake Detector**: DINOv2 ViT-S/14 deployed (val F1 86.08%, test F1 83.75%; superseded the earlier EfficientNet-B0 baseline)
- **AI Detector**: DINOv2 ViT-B/14 + logistic regression adopted (F1 92.54% test)
- **Audio Detector**: Spectra-AASIST3 deployed (pre-trained, not fine-tuned)
- **Fact-Check**: 5-stage pipeline implemented (Deepgram + Groq LLM + SerpApi)
- **Explainability**: Grad-CAM heatmaps implemented for visual detection
- **Frontend**: Next.js 16 with TypeScript and Tailwind CSS v4
- **Backend**: FastAPI with async PostgreSQL and WebSocket streaming
