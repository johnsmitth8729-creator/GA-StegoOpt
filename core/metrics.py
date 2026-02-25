import numpy as np
from skimage.metrics import structural_similarity as ssim
import cv2

def calculate_mse(img1, img2):
    """Calculates Mean Squared Error between two images."""
    if img1.shape != img2.shape:
        raise ValueError("Images must have the same dimensions")
    
    # Compute the MSE
    err = np.sum((img1.astype("float") - img2.astype("float")) ** 2)
    err /= float(img1.shape[0] * img1.shape[1] * img1.shape[2] if len(img1.shape) == 3 else 1)
    
    return err

def calculate_psnr(img1, img2):
    """Calculates Peak Signal-to-Noise Ratio between two images."""
    mse = calculate_mse(img1, img2)
    if mse == 0:
        return float('inf')  # Identical images
    
    # Assumes 8-bit image
    max_pixel = 255.0
    psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
    return psnr

def calculate_ssim(img1, img2):
    """Calculates Structural Similarity Index between two images."""
    if len(img1.shape) == 3:
        # Calculate SSIM for each channel and average
        score, _ = ssim(img1, img2, channel_axis=2, full=True)
        return score
    else:
        score, _ = ssim(img1, img2, full=True)
        return score

def evaluate_image_quality(original, stego):
    """Returns all 3 metrics as a dictionary."""
    return {
        'mse': calculate_mse(original, stego),
        'psnr': calculate_psnr(original, stego),
        'ssim': calculate_ssim(original, stego)
    }
