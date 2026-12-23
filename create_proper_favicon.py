#!/usr/bin/env python3
"""
Create a proper ICO favicon file for GeoMetrix Pro
"""

from PIL import Image, ImageDraw
import os

def create_ico_favicon():
    """Create a proper ICO favicon file"""
    
    # Create multiple sizes for ICO
    sizes = [16, 32, 48]
    images = []
    
    for size in sizes:
        # Create image with transparent background
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Scale the design based on size
        scale = size / 32
        
        # Define colors
        blue_light = (59, 130, 246)    # #3b82f6
        blue_medium = (37, 99, 235)    # #2563eb
        blue_dark = (29, 78, 216)      # #1d4ed8
        blue_shadow = (30, 64, 175)    # #1e40af
        
        # Draw the cubic shape (scaled)
        # Top face
        top_points = [(8*scale, 4*scale), (24*scale, 4*scale), (20*scale, 8*scale), (4*scale, 8*scale)]
        draw.polygon(top_points, fill=blue_light)
        
        # Front face
        front_points = [(4*scale, 8*scale), (20*scale, 8*scale), (20*scale, 24*scale), (4*scale, 24*scale)]
        draw.polygon(front_points, fill=blue_medium)
        
        # Right face (shadow)
        right_points = [(20*scale, 8*scale), (24*scale, 4*scale), (24*scale, 20*scale), (20*scale, 24*scale)]
        draw.polygon(right_points, fill=blue_shadow)
        
        # Add highlight
        highlight_points = [(6*scale, 6*scale), (18*scale, 6*scale), (16*scale, 8*scale), (4*scale, 8*scale)]
        draw.polygon(highlight_points, fill=(96, 165, 250, 80))
        
        images.append(img)
    
    # Save as ICO with multiple sizes
    images[0].save('static/favicon.ico', format='ICO', sizes=[(16, 16), (32, 32), (48, 48)])
    print("✅ ICO favicon created: static/favicon.ico")
    
    # Also save individual PNG files
    for i, img in enumerate(images):
        size = sizes[i]
        img.save(f'static/favicon-{size}.png', 'PNG')
        print(f"✅ {size}x{size} PNG created: static/favicon-{size}.png")
    
    return True

if __name__ == "__main__":
    try:
        create_ico_favicon()
        print("\n🎉 Professional ICO favicon created successfully!")
        print("📁 Files saved in static/ folder")
        print("🔄 Clear your browser cache to see the new favicon!")
    except Exception as e:
        print(f"❌ Error creating favicon: {e}")
