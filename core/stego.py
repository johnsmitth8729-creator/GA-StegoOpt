import numpy as np
import struct
import cv2

# Header format: length (4 bytes), start_pos (4 bytes), stride (4 bytes), channel_order (4 bytes)
HEADER_SIZE = 16 

# Permutations of channel orders (BGR, BRG, GBR, GRB, RBG, RGB)
CHANNEL_ORDERS = [
    (0, 1, 2), # BGR (OpenCV default)
    (0, 2, 1),
    (1, 0, 2),
    (1, 2, 0),
    (2, 0, 1),
    (2, 1, 0)
]

def string_to_binary(data: bytes):
    """Convert bytes to a list of bits."""
    return [int(b) for b in ''.join(format(byte, '08b') for byte in data)]

def binary_to_string(bits):
    """Convert a list of bits to bytes."""
    chars = []
    for i in range(0, len(bits), 8):
        byte = bits[i:i+8]
        chars.append(int(''.join(map(str, byte)), 2))
    return bytes(chars)

def _get_pixels_generator(img_shape, start_pos, stride, channel_order):
    """Yields (row, col, channel) coordinates based on embedding parameters."""
    rows, cols, channels = img_shape
    total_pixels = rows * cols
    
    pos = start_pos
    while True:
        row = pos // cols
        col = pos % cols
        if row >= rows:
            break
            
        for c in channel_order:
            yield (row, col, c)
            
        pos += stride

def check_capacity(img_shape, data_len, start_pos, stride):
    """Checks if the image has enough capacity for the data given parameters."""
    total_pixels_needed = (HEADER_SIZE * 8 + data_len * 8) // 3 + 1
    # Actually, bits needed:
    total_bits = data_len * 8
    
    # Available pixels from start_pos with stride
    rows, cols, _ = img_shape
    total_pixels = rows * cols
    available_pixels = (total_pixels - start_pos) // stride
    
    return (available_pixels * 3) >= total_bits


def embed_data(img, data: bytes, start_pos=100, stride=5, channel_order_idx=0):
    """
    Embeds data into an image using LSB.
    First embeddings the 16 bytes header sequentially at pixel 0.
    Then embeddings the data using GA parameters.
    """
    stego_img = img.copy()
    rows, cols, channels = stego_img.shape
    
    if not check_capacity(img.shape, len(data), start_pos, stride):
        raise ValueError("Payload too large or stride too high for this image capacity.")
    
    # Prepare header
    header_bytes = struct.pack('>IIII', len(data), start_pos, stride, channel_order_idx)
    header_bits = string_to_binary(header_bytes)
    
    # Prepare data bits
    data_bits = string_to_binary(data)
    
    # 1. Embed header sequentially at the very beginning (pixel 0, stride 1, basic BGR)
    h_idx = 0
    Basic_Gen = _get_pixels_generator(img.shape, 0, 1, CHANNEL_ORDERS[0])
    
    for _ in range(len(header_bits)):
        r, c, ch = next(Basic_Gen)
        stego_img[r, c, ch] = (stego_img[r, c, ch] & ~1) | header_bits[h_idx]
        h_idx += 1
        
    # 2. Embed actual data using parameters 
    # Must ensure the start_pos of data doesn't overlap with header!
    # Header takes 16 * 8 = 128 bits = 43 pixels. So start_pos must be > 43.
    if start_pos < 45:
        start_pos = 45 # Enforce safe start

    d_idx = 0
    Data_Gen = _get_pixels_generator(img.shape, start_pos, stride, CHANNEL_ORDERS[channel_order_idx])
    
    for _ in range(len(data_bits)):
        r, c, ch = next(Data_Gen)
        stego_img[r, c, ch] = (stego_img[r, c, ch] & ~1) | data_bits[d_idx]
        d_idx += 1
        
    return stego_img

def extract_data(img):
    """
    Extracts data from a stego image.
    First reads the header, then reads the data using the parsed parameters.
    """
    # 1. Read header
    header_bits = []
    Basic_Gen = _get_pixels_generator(img.shape, 0, 1, CHANNEL_ORDERS[0])
    
    for _ in range(HEADER_SIZE * 8):
        r, c, ch = next(Basic_Gen)
        header_bits.append(img[r, c, ch] & 1)
        
    header_bytes = binary_to_string(header_bits)
    try:
        data_len, start_pos, stride, channel_order_idx = struct.unpack('>IIII', header_bytes)
    except struct.error:
        raise ValueError("Failed to unpack header. The image might not contain stego data!")
        
    if start_pos < 45 or stride == 0 or channel_order_idx >= len(CHANNEL_ORDERS):
        raise ValueError("Invalid stego parameters read from header. Probably not a stego image.")
        
    # 2. Read data
    data_bits = []
    Data_Gen = _get_pixels_generator(img.shape, start_pos, stride, CHANNEL_ORDERS[channel_order_idx])
    
    for _ in range(data_len * 8):
        try:
            r, c, ch = next(Data_Gen)
            data_bits.append(img[r, c, ch] & 1)
        except StopIteration:
            raise ValueError("Reached end of image before extracting full payload. Image corrupted.")
            
    extracted_bytes = binary_to_string(data_bits)
    return extracted_bytes
