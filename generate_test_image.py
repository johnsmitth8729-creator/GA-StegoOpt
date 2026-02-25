import cv2
import numpy as np

# Create a simple 512x512 colorful gradient image to use as a cover
img = np.zeros((512, 512, 3), dtype=np.uint8)

for i in range(512):
    for j in range(512):
        img[i, j, 0] = (i + j) % 256 # Blue
        img[i, j, 1] = (i * 2) % 256 # Green
        img[i, j, 2] = (j * 2) % 256 # Red

cv2.imwrite('test_cover.png', img)
print("Generated 'test_cover.png' successfully.")
