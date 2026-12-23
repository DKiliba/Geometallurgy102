#!/usr/bin/env python3
"""
Create a professional blue cubic favicon for GeoMetrix Pro
"""

from PIL import Image, ImageDraw
import os

def create_favicon():
    """Create a 32x32 favicon with blue cubic design"""
    
    # Create a 32x32 image with transparent background
    size = 32
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Define colors (blue gradient)
    blue_light = (59, 130, 246)    # #3b82f6
    blue_medium = (37, 99, 235)    # #2563eb
    blue_dark = (29, 78, 216)      # #1d4ed8
    blue_shadow = (30, 64, 175)    # #1e40af
    
    # Draw the cubic shape (3D effect)
    # Top face
    top_points = [(8, 4), (24, 4), (20, 8), (4, 8)]
    draw.polygon(top_points, fill=blue_light)
    
    # Front face
    front_points = [(4, 8), (20, 8), (20, 24), (4, 24)]
    draw.polygon(front_points, fill=blue_medium)
    
    # Right face (shadow)
    right_points = [(20, 8), (24, 4), (24, 20), (20, 24)]
    draw.polygon(right_points, fill=blue_shadow)
    
    # Add highlight
    highlight_points = [(6, 6), (18, 6), (16, 8), (4, 8)]
    draw.polygon(highlight_points, fill=(96, 165, 250, 80))  # Semi-transparent
    
    # Save as PNG
    img.save('static/favicon.png', 'PNG')
    print("✅ Favicon created: static/favicon.png")
    
    # Also create a 16x16 version
    img16 = img.resize((16, 16), Image.Resampling.LANCZOS)
    img16.save('static/favicon-16.png', 'PNG')
    print("✅ 16x16 favicon created: static/favicon-16.png")
    
    return True

if __name__ == "__main__":
    try:
        create_favicon()
        print("\n🎉 Professional blue cubic favicon created successfully!")
        print("📁 Files saved in static/ folder")
        print("🌐 Update your HTML to use: favicon.png")
    except Exception as e:
        print(f"❌ Error creating favicon: {e}")
        print("💡 Make sure PIL (Pillow) is installed: pip install Pillow")
