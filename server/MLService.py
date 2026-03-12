import io
import os
from glob import glob
from pathlib import Path
import torch
import torchvision.transforms as transforms
from torchvision import models
from PIL import Image
import torch.nn.functional as F

# Define the 10 classes exact alphabetically as derived from PyTorch ImageFolder
E_WASTE_CLASSES = [
    "Battery", "Keyboard", "Microwave", "Mobile", "Mouse", 
    "PCB", "Player", "Printer", "Television", "Washing Machine"
]

class EwasteClassifier:
    def __init__(self, weights_path: str = None):
        self.base_dir = Path(__file__).resolve().parent
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.is_mock = False
        self.mode = "trained"
        self.prototypes = None
        self.status_note = ""

        env_weights = os.getenv("MODEL_WEIGHTS_PATH")
        candidate_weights = weights_path or env_weights or str(self.base_dir / "final_model.pth")
        candidate_weights_path = Path(candidate_weights)
        if not candidate_weights_path.is_absolute():
            candidate_weights_path = self.base_dir / candidate_weights_path
        self.weights_path = str(candidate_weights_path)
        
        # Initialize MobileNetV2
        self.model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.IMAGENET1K_V1)
        
        # Replace the classifier head to match our 10 classes
        self.model.classifier[1] = torch.nn.Linear(self.model.last_channel, len(E_WASTE_CLASSES))
        self.model.to(self.device)

        # Base ImageNet Transforms for MobileNetV2
        self.transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
        
        # Load custom weights if available
        if self.weights_path and os.path.exists(self.weights_path):
            try:
                self.model.load_state_dict(torch.load(self.weights_path, map_location=self.device))
                self.model.eval()
                print("🧠 [ML SERVICE] Custom weights loaded successfully.")
                self.status_note = f"Loaded trained weights from {self.weights_path}"
            except Exception as e:
                print(f"⚠️ [ML SERVICE] Failed to load custom weights from {self.weights_path}: {e}")
                self.status_note = f"Weights load failed: {e}"
                self._activate_prototype_mode()
        else:
            self.status_note = f"Weights not found at {self.weights_path}"
            self._activate_prototype_mode()

    def _activate_prototype_mode(self):
        print("⚠️ [ML SERVICE] No trained weights found. Trying prototype mode from dataset embeddings.")
        self.mode = "prototype"
        self.model.eval()
        built = self._build_class_prototypes()
        if not built:
            print("⚠️ [ML SERVICE] Prototype mode failed. Falling back to mock mode.")
            self.mode = "mock"
            self.is_mock = True
            self.status_note = f"{self.status_note}; prototype build failed"

    def _extract_embedding(self, image: Image.Image) -> torch.Tensor:
        tensor = self.transform(image).unsqueeze(0).to(self.device)
        with torch.no_grad():
            features = self.model.features(tensor)
            pooled = F.adaptive_avg_pool2d(features, 1).flatten(1)
            normalized = F.normalize(pooled, p=2, dim=1)
        return normalized.squeeze(0).cpu()

    def _build_class_prototypes(self) -> bool:
        env_dataset = os.getenv("MODEL_DATASET_DIR")
        data_root_path = Path(env_dataset) if env_dataset else (self.base_dir / "data" / "train")
        if not data_root_path.is_absolute():
            data_root_path = self.base_dir / data_root_path

        data_root = str(data_root_path)
        if not os.path.isdir(data_root):
            print(f"⚠️ [ML SERVICE] Dataset directory not found: {data_root}")
            return False

        class_prototypes = {}
        max_samples_per_class = int(os.getenv("MODEL_PROTOTYPE_SAMPLES", "8"))

        for class_name in E_WASTE_CLASSES:
            class_dir = os.path.join(data_root, class_name)
            if not os.path.isdir(class_dir):
                continue

            image_paths = sorted(
                glob(os.path.join(class_dir, "*.jpg"))
                + glob(os.path.join(class_dir, "*.jpeg"))
                + glob(os.path.join(class_dir, "*.png"))
            )[:max_samples_per_class]

            embeddings = []
            for image_path in image_paths:
                try:
                    image = Image.open(image_path).convert("RGB")
                    embeddings.append(self._extract_embedding(image))
                except Exception:
                    continue

            if embeddings:
                prototype = torch.stack(embeddings, dim=0).mean(dim=0)
                prototype = F.normalize(prototype, p=2, dim=0)
                class_prototypes[class_name] = prototype

        if not class_prototypes:
            return False

        self.prototypes = class_prototypes
        self.status_note = f"Prototype mode active using {data_root} with {len(class_prototypes)} classes"
        print(f"🧠 [ML SERVICE] Prototype mode active with {len(class_prototypes)} classes.")
        return True

    def _resolve_ambiguous_prediction(self, top_predictions: list, image: Image.Image):
        if len(top_predictions) < 2:
            return top_predictions[0][0], "Direct top-score selection"

        top_label, top_score = top_predictions[0]
        second_label, second_score = top_predictions[1]
        gap = top_score - second_score

        width, height = image.size
        aspect_ratio = (height / width) if width else 1.0

        if gap < 0.05:
            labels = {top_label, second_label}
            if labels == {"Mobile", "Microwave"}:
                if aspect_ratio >= 1.2:
                    return "Mobile", f"Ambiguous score gap ({gap:.3f}); portrait aspect ratio ({aspect_ratio:.2f}) favors Mobile"
                if gap < 0.03 and second_label == "Mobile":
                    return "Mobile", f"Ambiguous Mobile/Microwave scores ({gap:.3f}); biasing to Mobile for safety"

        return top_label, f"Top-score selection with confidence gap {gap:.3f}"

    def predict(self, image_bytes: bytes) -> dict:
        """
        Processes the image and predicts the e-waste category.
        If custom weights are missing, it processes the image but returns a MOCK response.
        """
        try:
            # Full Image Processing Pipeline
            image = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            tensor = self.transform(image).unsqueeze(0).to(self.device)
            
            if self.mode == "prototype" and self.prototypes:
                embedding = self._extract_embedding(image)
                scores = []
                for label, proto in self.prototypes.items():
                    score = float(torch.dot(embedding, proto))
                    norm_score = max(0.0, min(1.0, (score + 1.0) / 2.0))
                    scores.append((label, norm_score))

                scores.sort(key=lambda x: x[1], reverse=True)
                best_label, explanation = self._resolve_ambiguous_prediction(scores, image)
                confidence = dict(scores).get(best_label, scores[0][1])
                top_predictions = [
                    {"label": label, "confidence": round(conf, 4)}
                    for label, conf in scores[:3]
                ]
                return {
                    "label": best_label or "Unknown",
                    "confidence": round(confidence, 4),
                    "top_predictions": top_predictions,
                    "decision_reason": explanation,
                    "mode": self.mode,
                    "is_mock": False,
                }

            if self.is_mock:
                # Still running the tensor through the model to ensure pipeline works
                with torch.no_grad():
                    _ = self.model(tensor)
                
                # Mock a prediction based on image size to at least make it seem deterministic
                mock_idx = (len(image_bytes) % len(E_WASTE_CLASSES))
                top_predictions = [
                    {"label": E_WASTE_CLASSES[mock_idx], "confidence": 0.15},
                    {"label": E_WASTE_CLASSES[(mock_idx + 1) % len(E_WASTE_CLASSES)], "confidence": 0.1},
                    {"label": E_WASTE_CLASSES[(mock_idx + 2) % len(E_WASTE_CLASSES)], "confidence": 0.08},
                ]
                return {
                    "label": E_WASTE_CLASSES[mock_idx],
                    "confidence": 0.15,
                    "top_predictions": top_predictions,
                    "decision_reason": "Mock fallback based on deterministic hash",
                    "mode": self.mode,
                    "is_mock": True,
                }
            else:
                with torch.no_grad():
                    outputs = self.model(tensor)
                    probs = torch.softmax(outputs, dim=1)
                    _, predicted = torch.max(outputs, 1)
                    confidence = float(probs[0, predicted.item()].item())
                    top_probs, top_indices = torch.topk(probs[0], k=min(3, len(E_WASTE_CLASSES)))
                    top_predictions = [
                        {
                            "label": E_WASTE_CLASSES[int(top_indices[i].item())],
                            "confidence": round(float(top_probs[i].item()), 4),
                        }
                        for i in range(top_probs.size(0))
                    ]
                    return {
                        "label": E_WASTE_CLASSES[predicted.item()],
                        "confidence": round(confidence, 4),
                        "top_predictions": top_predictions,
                        "decision_reason": "Top softmax probability from trained classifier",
                        "mode": self.mode,
                        "is_mock": False,
                    }
                    
        except Exception as e:
            print(f"💥 [ML SERVICE] Pipeline crashed during prediction: {e}")
            raise Exception("IMAGE PROCESSING PIPELINE FAILURE.")

# Instantiate a global instance
classifier = EwasteClassifier()
