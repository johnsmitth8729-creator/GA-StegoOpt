import time
from core.ga import StegoGA
from core.stego import embed_data
from core.metrics import evaluate_image_quality
from core.crypto import encrypt_text

def run_experiment(cover_image, payload_text, password=""):
    """
    Compares standard LSB against GA-optimized LSB.
    """
    # 1. Encrypt payload
    encrypted_payload = encrypt_text(payload_text, password)
    
    # 2. Standard LSB (start_pos=46, stride=1, sequence=0)
    start_time = time.time()
    std_stego = embed_data(cover_image, encrypted_payload, start_pos=46, stride=1, channel_order_idx=0)
    std_time = time.time() - start_time
    std_metrics = evaluate_image_quality(cover_image, std_stego)
    
    # 3. GA LSB
    start_time = time.time()
    # Using small population for faster web response, but enough to show improvement
    ga = StegoGA(cover_image, encrypted_payload, population_size=10, generations=5)
    ga_result = ga.run()
    ga_time = time.time() - start_time
    
    ga_metrics = evaluate_image_quality(cover_image, ga_result['stego_image'])
    
    result = {
        'standard': {
            'metrics': std_metrics,
            'time': std_time,
            'params': {'start_pos': 46, 'stride': 1, 'channel_order_idx': 0}
        },
        'ga_optimized': {
            'metrics': ga_metrics,
            'time': ga_time,
            'params': ga_result['best_params']
        },
        'improvement': {
            'psnr': ga_metrics['psnr'] - std_metrics['psnr'],
            'mse': std_metrics['mse'] - ga_metrics['mse'], # Positive means GA has lower MSE
            'ssim': ga_metrics['ssim'] - std_metrics['ssim']
        }
    }
    
    return result
