# Steganography Optimization System using Genetic Algorithm

A professional, modular Steganography system that hides encrypted text inside images using a Genetic Algorithm (GA) to optimize the embedding locations, resulting in higher PSNR, SSIM, and lower MSE compared to standard sequential LSB.

## Core Features
1. **Steganography Engine**: Advanced LSB (Least Significant Bit) techniques.
2. **Genetic Algorithm**: Optimizes starting offset, pixel stride, and RGB channel order to find the best possible embedding mapping that minimizes image degradation.
3. **AES Security**: Uses `cryptography.fernet` to securely encrypt text with an optional user key *before* embedding.
4. **Experimental Module**: Compare standard LSB against GA-optimized LSB visually via Chart.js and detailed tables.
5. **Modern Interface**: Glassmorphism dark mode UI built with Bootstrap 5 and Vanilla JS.

## Installation

1. Create a virtual environment (optional but recommended):
```bash
python -m venv venv
venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

1. Start the Flask server:
```bash
python app.py
```

2. Open your browser and navigate to:
```
http://127.0.0.1:5000
```

## How to Test
1. You can generate a test image by running: `python generate_test_image.py`
2. Go to `http://127.0.0.1:5000/`.
3. Upload `test_cover.png`, enter a secret message, and optionally a password.
4. Ensure "Optimize with GA" is checked and hit "Embed Message".
5. Download the resulting `stego_image.png`.
6. Go to the Extract page (`/decrypt`), upload `stego_image.png`, enter the password (if you set one), and extract the message.
7. Go to the Experiments page (`/experiment`) to see the difference GA makes over standard LSB.

## Project Structure
- `core/stego.py`: Structural LSB implementation.
- `core/ga.py`: Genetic Algorithm optimization for finding optimal embedding parameters.
- `core/crypto.py`: AES based encryption protocol.
- `core/metrics.py`: PSNR, MSE, SSIM calculations.
- `core/experiment.py`: Evaluation and comparison logic.
- `app.py`: Flask application routes.
- `static / templates`: Frontend assets.
