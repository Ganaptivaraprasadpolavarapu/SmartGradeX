from PIL import Image, ImageDraw, ImageFont
import os

def create_icon(size, output_path):
    # Create a new image with a white background
    image = Image.new('RGB', (size, size), 'white')
    draw = ImageDraw.Draw(image)
    
    # Draw a colored rectangle as background
    draw.rectangle([0, 0, size, size], fill='#4F46E5')
    
    # Draw the text
    text = "SGX"
    font_size = int(size * 0.4)  # Adjust font size based on icon size
    
    # Use a default font since we can't guarantee custom fonts
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except:
        font = ImageFont.load_default()
    
    # Get text size
    text_width = draw.textlength(text, font=font)
    text_height = font_size
    
    # Calculate text position to center it
    x = (size - text_width) / 2
    y = (size - text_height) / 2
    
    # Draw the text in white
    draw.text((x, y), text, font=font, fill='white')
    
    # Save the image
    image.save(output_path, 'PNG')

def main():
    # Create icons directory if it doesn't exist
    icons_dir = 'static/images'
    if not os.path.exists(icons_dir):
        os.makedirs(icons_dir)
    
    # Create icons
    create_icon(192, os.path.join(icons_dir, 'icon-192x192.png'))
    create_icon(512, os.path.join(icons_dir, 'icon-512x512.png'))

if __name__ == '__main__':
    main()