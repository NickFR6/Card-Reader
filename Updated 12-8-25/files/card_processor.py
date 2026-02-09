# src/card_processor.py

"""Business card data extraction using LLM vision APIs."""

import base64
import json
import os
import re
from typing import Optional, Dict
from dataclasses import dataclass

import anthropic
import google.generativeai as genai
from PIL import Image
import io

@dataclass
class CardData:
    """Extracted business card information."""
    name: str
    title: Optional[str]
    company: str
    address: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    linkedin: Optional[str]
    confidence: float

CARD_EXTRACTION_PROMPT = """
Extract ALL information from this business card image. Return ONLY a JSON object with these exact fields:

{
    "name": "Full name of person",
    "title": "Job title / position",
    "company": "Company name",
    "address": "Full street address including city, state, zip",
    "phone": "Phone number",
    "email": "Email address",
    "linkedin": "LinkedIn URL if present, else null",
    "confidence": 0.95
}

CRITICAL RULES:
- If a field is not visible/readable, use null
- Format phone numbers as (XXX) XXX-XXXX
- Preserve exact company name spelling
- Include full address with city, state, ZIP
- Confidence score: 0.0-1.0 based on image clarity
"""

def resize_image_if_needed(image_bytes: bytes, max_size_mb: float = 4.0) -> bytes:
    """
    Aggressively resize/compress image to fit under max size (default 4MB for safety).
    
    Uses loop to keep compressing until under limit.
    """
    size_mb = len(image_bytes) / (1024 * 1024)
    
    if size_mb <= max_size_mb:
        return image_bytes
    
    print(f"  -> Image is {size_mb:.1f}MB, compressing to fit under {max_size_mb}MB...")
    
    try:
        img = Image.open(io.BytesIO(image_bytes))
        
        # Convert to RGB if needed (handles PNG with alpha)
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')
        
        # Start with original dimensions and high quality
        current_img = img
        quality = 85
        scale = 1.0
        
        for attempt in range(10):  # Max 10 attempts
            output = io.BytesIO()
            current_img.save(output, format='JPEG', quality=quality, optimize=True)
            result_bytes = output.getvalue()
            result_mb = len(result_bytes) / (1024 * 1024)
            
            if result_mb <= max_size_mb:
                print(f"  -> Compressed to {result_mb:.1f}MB (quality={quality}, scale={scale:.0%})")
                return result_bytes
            
            # Still too big - reduce quality first, then dimensions
            if quality > 50:
                quality -= 10
            else:
                # Quality at minimum, reduce dimensions
                scale -= 0.15
                if scale < 0.3:
                    scale = 0.3  # Don't go below 30%
                new_w = int(img.width * scale)
                new_h = int(img.height * scale)
                current_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                quality = 70  # Reset quality for smaller image
        
        # Final fallback - aggressive resize
        print(f"  -> Using aggressive fallback compression...")
        final_scale = (max_size_mb / size_mb) ** 0.5 * 0.7
        new_w = int(img.width * final_scale)
        new_h = int(img.height * final_scale)
        final_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        final_img.save(output, format='JPEG', quality=50, optimize=True)
        result_bytes = output.getvalue()
        print(f"  -> Final size: {len(result_bytes)/(1024*1024):.1f}MB ({new_w}x{new_h})")
        return result_bytes
        
    except Exception as e:
        print(f"  -> Error resizing image: {e}, using original")
        return image_bytes

def extract_card_data(image_bytes: bytes) -> Optional[CardData]:
    """
    Extract business card data using LLM vision with fallback.

    PRIMARY: Anthropic Claude (claude-sonnet-4-20250514)
    FALLBACK: Gemini (gemini-2.5-pro)
    """
    # Resize image if needed to stay under 5MB API limit
    image_bytes = resize_image_if_needed(image_bytes)

    providers = [
        (extract_with_anthropic, "Anthropic"),
        (extract_with_gemini, "Gemini")
    ]

    for provider_func, provider_name in providers:
        try:
            result = provider_func(image_bytes)
            if result and result.get("name") and result.get("company"):
                print(f"  [OK] Extracted with {provider_name}")
                return CardData(
                    name=result["name"],
                    title=result.get("title"),
                    company=result["company"],
                    address=result.get("address"),
                    phone=result.get("phone"),
                    email=result.get("email"),
                    linkedin=result.get("linkedin"),
                    confidence=result.get("confidence", 0.8)
                )
        except Exception as e:
            print(f"  [FAIL] {provider_name} failed: {e}")
            continue

    return None

def extract_with_anthropic(image_bytes: bytes) -> Optional[Dict]:
    """Extract card data using Anthropic Claude vision."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    try:
        client = anthropic.Anthropic(api_key=api_key)
        encoded_data = base64.b64encode(image_bytes).decode()

        # Detect mime type from image bytes
        if image_bytes.startswith(b'\xff\xd8\xff'):
            mime_type = "image/jpeg"
        elif image_bytes.startswith(b'\x89PNG'):
            mime_type = "image/png"
        else:
            mime_type = "image/jpeg"

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": CARD_EXTRACTION_PROMPT},
                    {"type": "image", "source": {
                        "type": "base64",
                        "media_type": mime_type,
                        "data": encoded_data
                    }}
                ]
            }]
        )

        content = response.content[0].text
        match = re.search(r'\{.*\}', content, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return None

    except Exception as e:
        print(f"  Anthropic error: {e}")
        return None

def extract_with_gemini(image_bytes: bytes) -> Optional[Dict]:
    """Fallback provider using Gemini vision."""
    api_key = os.getenv("GOOGLE_AI_API_KEY")
    if not api_key:
        return None

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-pro")

        # Convert bytes to PIL Image for Gemini
        image = Image.open(io.BytesIO(image_bytes))

        response = model.generate_content([CARD_EXTRACTION_PROMPT, image])

        match = re.search(r'\{.*\}', response.text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return None

    except Exception as e:
        print(f"  Gemini error: {e}")
        return None
