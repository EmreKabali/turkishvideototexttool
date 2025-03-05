#!/usr/bin/env python3
import os
import sys
import requests
import zipfile
import shutil
from tqdm import tqdm

def download_model(model_name="vosk-model-small-en-us-0.15"):
    """
    Download a Vosk model and extract it to the 'model' directory.
    
    Args:
        model_name: Name of the model to download (default: small English model)
    """
    model_url = f"https://alphacephei.com/vosk/models/{model_name}.zip"
    zip_path = f"{model_name}.zip"
    
    # Create model directory if it doesn't exist
    if os.path.exists("model"):
        print("Model directory already exists. Removing...")
        shutil.rmtree("model")
    
    print(f"Downloading model: {model_name}")
    print(f"URL: {model_url}")
    
    # Download the model
    try:
        response = requests.get(model_url, stream=True)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        block_size = 1024  # 1 Kibibyte
        
        with open(zip_path, 'wb') as f, tqdm(
            desc=model_name,
            total=total_size,
            unit='iB',
            unit_scale=True,
            unit_divisor=1024,
        ) as bar:
            for data in response.iter_content(block_size):
                size = f.write(data)
                bar.update(size)
        
        print("Download complete. Extracting...")
        
        # Extract the model
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(".")
        
        # Rename the extracted directory to 'model'
        os.rename(model_name, "model")
        
        # Remove the zip file
        os.remove(zip_path)
        
        print("Model extraction complete. Ready to use!")
        
    except requests.exceptions.RequestException as e:
        print(f"Error downloading model: {e}")
        sys.exit(1)
    except zipfile.BadZipFile:
        print("Error: Downloaded file is not a valid zip file.")
        if os.path.exists(zip_path):
            os.remove(zip_path)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # List of available models
    models = {
        "1": "vosk-model-small-en-us-0.15",      # Small English model (80MB)
        "2": "vosk-model-en-us-0.22",            # Medium English model (1.8GB)
        "3": "vosk-model-en-us-0.22-lgraph",     # Medium English model with better accuracy (1.9GB)
        "4": "vosk-model-small-fr-0.22",         # Small French model (41MB)
        "5": "vosk-model-small-de-0.15",         # Small German model (45MB)
        "6": "vosk-model-small-es-0.42",         # Small Spanish model (39MB)
    }
    
    print("Vosk Model Downloader")
    print("=====================")
    print("Available models:")
    for key, model in models.items():
        print(f"{key}. {model}")
    
    choice = input("\nSelect a model to download (1-6) [default=1]: ").strip() or "1"
    
    if choice in models:
        download_model(models[choice])
    else:
        print("Invalid choice. Please select a number between 1 and 6.")
        sys.exit(1) 