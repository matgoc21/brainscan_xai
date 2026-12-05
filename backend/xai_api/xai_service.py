import io
import uuid
import numpy as np
import torch
import torch.nn as nn
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from torchvision import transforms
from captum.attr import LayerGradCam, LayerAttribution
from django.core.files.base import ContentFile

from .model import ResidualCustomCNN

device = torch.device("cpu")
model = ResidualCustomCNN(num_classes=4)
model.load_state_dict(
    torch.load('xai_api/best_brain_tumor_model_focal_v2.pth', map_location=device)
)
model.eval()

layer_gc = LayerGradCam(model, model.get_target_layer())
HEATMAP_CMAP = plt.get_cmap('jet')

CLASSES = ['glioma', 'meningioma', 'notumor', 'pituitary']

preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def generate_gradcam_and_predict(image_file):
    image_file.seek(0)
    img = Image.open(image_file).convert('RGB')
    orig_w, orig_h = img.size

    input_tensor = preprocess(img).unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(input_tensor)
        probabilities = nn.functional.softmax(outputs[0], dim=0)
        confidence, pred_class_idx = torch.max(probabilities, 0)

    predicted_class = CLASSES[pred_class_idx.item()]

    all_probs = {
        CLASSES[i]: round(probabilities[i].item() * 100, 2)
        for i in range(len(CLASSES))
    }
    model.zero_grad(set_to_none=True)
    attributions = layer_gc.attribute(
        input_tensor,
        target=pred_class_idx,
        relu_attributions=True,
    )
    upsampled_attr = LayerAttribution.interpolate(
        attributions,
        (orig_h, orig_w),
        interpolate_mode='bilinear',
    )
    attr_np = np.maximum(upsampled_attr.squeeze().cpu().detach().numpy(), 0.0)

    max_val = float(np.max(attr_np))
    if max_val > 0.0:
        attr_np = attr_np / max_val

   
    heatmap_rgb = (HEATMAP_CMAP(attr_np)[..., :3] * 255).astype(np.uint8)
    heatmap_img = Image.fromarray(heatmap_rgb, mode='RGB')

    buf = io.BytesIO()
    heatmap_img.save(buf, format='PNG')
    buf.seek(0)

    filename = f"heatmap_{predicted_class}_{uuid.uuid4().hex[:8]}.png"
    heatmap_file = ContentFile(buf.read(), name=filename)

    return {
        "prediction": predicted_class,
        "confidence": round(confidence.item() * 100, 2),
        "probabilities": all_probs,
        "heatmap_file": heatmap_file,
    }