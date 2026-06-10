import argparse
import shutil
from pathlib import Path
from PIL import Image, ImageOps

DEFAULT_WIDTH = 800
DEFAULT_HEIGHT = 600

def process_images(input_dir, output_dir, width, height, quality=95, small_action="upscale", pad_color="black"):
    """
    Reads images from input_dir and its subfolders, resizes and center-crops them
    to (width, height), and saves all normalized images directly to output_dir.
    Handles images smaller than the target dimensions based on small_action.
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    
    if not input_path.exists():
        print(f"Error: Input directory '{input_dir}' does not exist.")
        return

    if not output_path.exists():
        output_path.mkdir(parents=True)
        print(f"Created output directory: {output_path}")
    else:
        for child in output_path.iterdir():
            if child.is_dir():
                shutil.rmtree(child)

    # Common image extensions
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tiff'}
    
    processed_count = 0
    skipped_count = 0
    error_count = 0
    output_names = set()
    
    print(f"Processing images from '{input_dir}' to '{output_dir}'...")
    print(f"Target size: {width}x{height}, Quality: {quality}, Action for small images: {small_action}")

    for file_path in input_path.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in image_extensions:
            try:
                relative_path = file_path.relative_to(input_path)
                with Image.open(file_path) as img:
                    src_w, src_h = img.size
                    is_small = src_w < width or src_h < height
                    original_format = img.format
                    status = "[OK]"

                    if is_small:
                        if small_action == "skip":
                            print(f"  [SKIP] {relative_path} ({src_w}x{src_h} is smaller than {width}x{height})")
                            skipped_count += 1
                            continue
                        elif small_action == "pad":
                            # ImageOps.pad resizes to fit inside the target dimensions and pads the rest
                            processed_img = ImageOps.pad(img, (width, height), color=pad_color, centering=(0.5, 0.5))
                            status = "[PAD]"
                        else: # upscale (default)
                            processed_img = ImageOps.fit(img, (width, height), Image.Resampling.LANCZOS)
                            status = "[UPSCALED]"
                    else:
                        # ImageOps.fit resizes and crops from the center
                        processed_img = ImageOps.fit(img, (width, height), Image.Resampling.LANCZOS)
                    
                    target_file = output_path / file_path.name
                    if target_file.name in output_names:
                        counter = 2
                        while True:
                            target_file = output_path / f"{file_path.stem}_{counter}{file_path.suffix}"
                            if target_file.name not in output_names:
                                break
                            counter += 1
                    output_names.add(target_file.name)
                    
                    save_params = {}
                    if original_format in ['JPEG', 'WEBP']:
                        save_params['quality'] = quality
                        save_params['subsampling'] = 0
                    
                    processed_img.save(target_file, format=original_format, **save_params)
                    
                print(f"  {status} {relative_path}")
                processed_count += 1
            except Exception as e:
                print(f"  [ERROR] {file_path}: {e}")
                error_count += 1
    
    print(f"\nDone! Processed: {processed_count}, Skipped: {skipped_count}, Errors: {error_count}")

def main():
    parser = argparse.ArgumentParser(description="Batch resize and crop images to a specific size.")
    parser.add_argument("--input", "-i", default="input", help="Source directory (default: 'input')")
    parser.add_argument("--output", "-o", default="result", help="Result directory (default: 'result')")
    parser.add_argument("--width", "-w", type=int, default=DEFAULT_WIDTH, help=f"Target width in pixels (default: {DEFAULT_WIDTH})")
    parser.add_argument("--height", "-ht", type=int, default=DEFAULT_HEIGHT, help=f"Target height in pixels (default: {DEFAULT_HEIGHT})")
    parser.add_argument("--quality", "-q", type=int, default=95, help="Quality for lossy formats (0-100, default: 95)")
    parser.add_argument("--small-action", "-s", choices=["upscale", "skip", "pad"], default="upscale", 
                        help="Action for images smaller than target: upscale (default), skip, or pad")
    parser.add_argument("--pad-color", "-c", default="black", help="Padding color if small-action is 'pad' (default: 'black')")

    args = parser.parse_args()
    
    process_images(args.input, args.output, args.width, args.height, args.quality, args.small_action, args.pad_color)

if __name__ == "__main__":
    main()
