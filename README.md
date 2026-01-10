# FrameDirect 🖼️📺

A specialized Samsung Frame TV art management system with PWA web interface for direct Frame TV Art Mode integration.

## ✨ Features

- **Direct Frame TV Integration**: Native Samsung Frame TV Art Mode API
- **PWA Web Interface**: Mobile-optimized interface for iPhone/Android control
- **Directory Navigation**: Hierarchical photo browsing with Up/Down navigation
- **Dual Upload Modes**: "Show Now" (immediate display) vs "Add to Collection" (upload only)
- **Batch Directory Upload**: Upload entire folders with confirmation
- **TV-Native Matting**: Professional gallery-style presentation via Frame TV's built-in matting
- **HEIC Support**: Full iPhone photo compatibility
- **Format Support**: JPEG, PNG, HEIC formats

## 🎯 Architecture

**FrameDirect Flow:**
```
Photos → TV-Native Processing → Samsung TV API → Frame TV Art Mode
```

### Image Processing
- Resize images to fit within 1920x1080 (preserve aspect ratio)
- EXIF orientation correction for proper display
- 95% JPEG quality for optimal Frame TV display
- No artificial white borders - TV's native matte system handles framing
- 16:9 aspect ratio images display full-screen without matting

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Samsung Frame TV on same network
- Photo collection accessible to Docker

### Installation

1. **Clone repository**
   ```bash
   git clone https://github.com/ex-rookie/framedirect.git
   cd framedirect
   ```

2. **Configure docker-compose.yml**
   ```yaml
   environment:
     - TV_IP=                 # Your Frame TV IP address
     - DEFAULT_START_DIR=     # Starting directory (optional)
   volumes:
     - /path/to/your/photos:/photos:ro  # Your photo directory
   ```

3. **Start FrameDirect**
   ```bash
   docker-compose up -d
   ```

4. **Access web interface**
   - Open: `http://localhost:8218`
   - Add to iPhone home screen for PWA experience

## ⚙️ Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `TV_IP` | Required | Samsung Frame TV IP address |
| `PHOTOS_DIR` | `/photos` | Root directory containing photos |
| `DEFAULT_START_DIR` | `""` | Starting directory (empty = root) |
| `PORT` | `8218` | Web interface port |

### Docker Compose Example

```yaml
version: '3.8'
services:
  framedirect:
    build: .
    network_mode: host  # Recommended for Linux
    # ports:            # Alternative for Windows
    #   - "8218:8218"
    environment:
      - TV_IP=${TV_IP}
      - DEFAULT_START_DIR=${DEFAULT_START_DIR}
    volumes:
      - ${PHOTOS_PATH}:/photos:ro
    restart: unless-stopped
```

## 📱 Usage

### Web Interface
1. **Navigate**: Browse your photo collection with directory navigation
2. **Select**: Tap any image or directory
3. **Upload**: Use floating "Show Now" or "Add to Collection" buttons
4. **Directory Upload**: Select folder and upload all images at once

### Actions
- **Show Now**: Immediately display image on Frame TV
- **Add to Collection**: Upload to TV's collection without switching
- **Directory Upload**: Batch upload all images in selected folder

## 🏗️ Project Structure

```
framedirect/
├── src/
│   ├── app.py                   # Main Flask application
│   └── templates/
│       └── framedirect.html     # PWA web interface
├── docker-compose.yml           # Container orchestration
├── Dockerfile                   # Container build
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment configuration template
└── README.md                    # This file
```

## 🖼️ Image Collections

### Adding Your Own Photos
Mount any directory containing JPEG, PNG, or HEIC images:
```bash
# Set in .env file
PHOTOS_PATH=/path/to/your/photos
```

## 🔧 Technical Details

### Samsung TV Library
FrameDirect uses the enhanced [NickWaterton/samsung-tv-ws-api](https://github.com/NickWaterton/samsung-tv-ws-api) library for reliable Frame TV communication.

### Docker Networking
- **Linux**: Use `network_mode: host` for optimal performance
- **Windows**: Use port mapping `ports: ["8218:8218"]`

### Dependencies
- **Flask 3.1.2**: Web framework
- **Pillow 11.1.0**: Image processing
- **pillow-heif 1.1.1**: HEIC support
- **samsungtvws**: Samsung TV API (from Git repo)

## 🔧 Troubleshooting

### TV Connection Issues
1. **Verify TV IP**: Check Frame TV network settings
2. **Network Access**: Ensure TV and server on same network
3. **Art Mode**: Enable Art Mode on Frame TV
4. **Permissions**: Accept connection prompt on TV

### Common Solutions
```bash
# Check TV connectivity
curl http://YOUR_TV_IP:8001/api/v2/

# View container logs
docker-compose logs framedirect

# Restart service
docker-compose restart
```

### Upload Issues
- Ensure using correct samsungtvws library version (from Git repo)
- Check Docker networking mode (host vs bridge)
- Verify image file permissions and formats

## 🆚 FrameDirect vs FrameCast

### When to Use FrameDirect
- ✅ You own a Samsung Frame TV
- ✅ Want native Art Mode integration
- ✅ Prefer direct TV control over casting
- ✅ Want optimal Art Mode display quality

### When to Use FrameCast
- ✅ You have any Chromecast-compatible device
- ✅ Want weather and time overlays
- ✅ Need background music support
- ✅ Want universal device compatibility

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Samsung SmartThings API](https://developer.smartthings.com/) for Frame TV integration
- [NickWaterton/samsung-tv-ws-api](https://github.com/NickWaterton/samsung-tv-ws-api) for reliable Samsung TV communication
- [Pillow](https://python-pillow.org/) for image processing
- [Flask](https://flask.palletsprojects.com/) for the web framework

---

**Made with ❤️ for Samsung Frame TV enthusiasts**