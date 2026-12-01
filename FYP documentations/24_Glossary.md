# Glossary

## A

**AASIST**: Audio Anti-Spoofing with Integrated Spectro-Temporal features. A deep learning architecture for detecting spoofed audio. Used as a baseline in Baseera AI experiments but not deployed.

**Adaptive Frame Sampling**: Technique of selecting frames from a video at a rate proportional to the video's duration, ensuring temporal coverage without excessive processing.

**AI-Generated Content**: Media (images, video, audio) created entirely by artificial intelligence models such as GANs or diffusion models, as opposed to authentic human-created content.

**ASVspoof**: The main academic benchmark challenge for audio anti-spoofing/detection of synthetic speech.

## C

**Celeb-DF**: A celebrity face-swap deepfake dataset containing high-quality face-swapped videos of celebrities.

**Confidence Score**: A numerical value (0-1) representing the model's certainty in its prediction.

**Cross-Model Validation**: Using predictions from one model to validate or filter predictions from another model.

## D

**Deepfake**: Synthetic media where a person's face or body is replaced with someone else's using AI techniques, typically face-swap or reenactment.

**Deepgram**: A cloud-based speech-to-text API service used for audio transcription in Baseera AI.

**DINOv2**: Self-supervised Vision Transformer models developed by Meta AI. Pretrained on large image datasets without labels, producing high-quality visual embeddings.

**DINOv2 ViT-B/14**: DINOv2 variant with ViT-Base backbone, patch size 14, hidden size 768. Used as the AI detector backbone.

**DINOv2 ViT-S/14**: DINOv2 variant with ViT-Small backbone, patch size 14, hidden size 384. Deployed as the deepfake detector backbone.

## E

**EfficientNet-B0**: A lightweight CNN architecture optimized for efficiency. Used as the original deepfake detector baseline before being superseded by DINOv2 ViT-S/14.

**Embedding**: A dense vector representation of input data (image, audio) produced by a neural network's intermediate layer.

**Explainability**: The ability to understand and interpret why a model made a specific prediction, typically through visualization techniques.

## F

**Face Tracking**: Associating face detections across consecutive video frames to maintain identity continuity.

**FaceForge/FF++**: FaceForensics++ — a benchmark dataset for face manipulation detection containing real and manipulated videos.

**F1 Score**: Harmonic mean of precision and recall, providing a balanced measure of classification performance. F1 = 2 × (precision × recall) / (precision + recall).

**False Negative Rate (FNR)**: Proportion of positive samples incorrectly classified as negative. FNR = FN / (FN + TP).

**False Positive Rate (FPR)**: Proportion of negative samples incorrectly classified as positive. FPR = FP / (FP + TN).

**Application Session**: A signed bearer token or HMAC-signed cookie issued by FastAPI and used to identify the authenticated user.

## G

**GAN (Generative Adversarial Network)**: A class of generative models where two neural networks (generator and discriminator) compete, producing increasingly realistic synthetic content.

**Groq**: Groq's large language model used in Baseera AI for claim extraction and verification in the fact-checking pipeline.

**Grad-CAM**: Gradient-weighted Class Activation Mapping — a technique for visualizing which regions of an image most influenced a CNN's prediction.

## H

**Hungarian Algorithm**: An optimization algorithm for assignment problems, used in Baseera AI for face tracking (matching detections across frames).

## I

**ImageNet Normalization**: Standard preprocessing that normalizes image pixel values using mean=[0.485, 0.456, 0.406] and std=[0.229, 0.224, 0.225], matching the distribution of ImageNet training data.

**Inference**: The process of using a trained model to make predictions on new, unseen data.

**IoU (Intersection over Union)**: A metric measuring the overlap between two bounding boxes. Used in face tracking for matching detections across frames.

## K

**KAN-AASIST**: Kolmogorov-Arnold Network-based Audio Anti-Spoofing architecture. The back-end classifier used in Spectra-AASIST3.

## M

**Master Split**: A data splitting strategy ensuring shared videos between two detectors are assigned to the same train/val/test split, preventing cross-detector data leakage.

**MTCNN**: Multi-task Cascaded Convolutional Networks — a face detection architecture used as the fallback face detector in Baseera AI.

**Multimodal Detection**: Analysis combining multiple data modalities (visual, audio, textual) for more robust detection.

## O

**ONNX Runtime**: An inference engine for ONNX (Open Neural Network Exchange) models, used to run Spectra-AASIST3 without PyTorch.

## P

**Precision**: Proportion of positive predictions that are actually correct. Precision = TP / (TP + FP).

**Preprocessing**: The transformation of raw input data (video frames, audio) into the format expected by the detection model.

**PySceneDetect**: A library for detecting scene changes in video, optionally used for frame sampling.

## R

**Recall**: Proportion of actual positive samples correctly identified. Recall = TP / (TP + FN).

**ROC Curve**: Receiver Operating Characteristic curve, plotting true positive rate vs false positive rate across thresholds.

## S

**SerpApi**: A web scraping API used to search Google for evidence in the fact-checking pipeline.

**Social-Media Compression**: The lossy video/audio compression applied by platforms (YouTube, TikTok, Instagram) that creates artifacts potentially confused with manipulation signatures.

**Specificity**: Proportion of actual negative samples correctly identified. Specificity = TN / (TN + FP). Also called True Negative Rate.

**Spectra-AASIST3**: A state-of-the-art audio anti-spoofing model combining XLS-R-300M spectral features with KAN-AASIST classification. Used as Baseera's audio deepfake detector.

## T

**Threshold**: The decision boundary probability value used to classify predictions (e.g., ≥0.45 = Fake, <0.45 = Real).

**Transfer Learning**: A technique where a model pretrained on one task is adapted for a different task, typically by replacing or fine-tuning the classifier head.

**True Negative (TN)**: Number of real/negative samples correctly classified as real/negative.

**True Positive (TP)**: Number of fake/positive samples correctly classified as fake/positive.

## V

**VAD (Voice Activity Detection)**: Detecting segments of speech in audio, used to identify speech regions for transcription.

## X

**XLS-R-300M**: A large self-supervised speech model (300M parameters) from Facebook, used as the front-end feature extractor in Spectra-AASIST3.

## Y

**yt-dlp**: A command-line tool for downloading videos from YouTube, TikTok, Instagram, and other platforms.
