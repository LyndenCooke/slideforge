import sys
import subprocess
import os

try:
    from pptx import Presentation
except ImportError:
    print("Installing python-pptx...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "python-pptx"])
    from pptx import Presentation

def extract_text(file_path):
    print(f"Reading presentation: {file_path}")
    prs = Presentation(file_path)
    output = []
    output.append(f"# Extracted Content from: {os.path.basename(file_path)}\n")
    
    for i, slide in enumerate(prs.slides):
        output.append(f"## Slide {i + 1}")
        slide_text_found = False
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text = shape.text.strip()
                if text:
                    output.append(text)
                    slide_text_found = True
        
        if not slide_text_found:
            output.append("*(No text found on this slide)*")
            
        output.append("\n---\n")
    
    return "\n".join(output)

if __name__ == "__main__":
    file_path = r"c:\Users\ASUS\Downloads\Copy of Y6 Autumn Block 1 GS1  Numbers to 1,000,000.pptx"
    try:
        content = extract_text(file_path)
        out_path = r"c:\Users\ASUS\brand guidelines\slideforge\extracted_presentation.md"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Successfully extracted {len(Presentation(file_path).slides)} slides.")
        print(f"Content saved to: {out_path}")
    except Exception as e:
        print(f"Error extracting presentation: {e}")
