# AI Conductor - Advanced Blender MCP Add-on

**A next-generation Blender add-on that uses Model Context Protocol (MCP) to enable AI agents to control Blender through natural language commands.**

[![Blender Version](https://img.shields.io/badge/Blender-4.2+-blue.svg)](https://www.blender.org/)
[![Python Version](https://img.shields.io/badge/Python-3.10+-green.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 🚀 Features

### Core Capabilities
- **Advanced MCP Integration**: Real-time AI communication via Model Context Protocol
- **Multi-AI Provider Support**: OpenAI GPT, Anthropic Claude, Ollama (local models), and custom endpoints
- **Professional UI**: Embedded chat interface with command preview and status indicators
- **Complete Scene Control**: Create entire environments from text descriptions
- **Smart Context Awareness**: AI understands current scene state and selection

### AI-Powered Operations
- **Object Manipulation**: Create, modify, delete, duplicate, parent/unparent objects
- **Material System**: Create and apply complex material networks
- **Lighting Setup**: Configure lighting rigs, HDRI environments, sun positioning
- **Animation Control**: Set keyframes, create animations, modify curves
- **Modifier Management**: Apply and configure all Blender modifiers
- **Camera Control**: Position cameras, set up shots, adjust settings
- **Rendering Setup**: Configure render settings, output formats, quality

### Advanced Features
- **Batch Operations**: Execute multiple related commands efficiently
- **Template System**: Pre-built templates for common scenarios
- **Voice Control**: Optional speech-to-text input
- **Error Recovery**: Graceful handling of failed operations
- **Undo/Redo Integration**: Seamless integration with Blender's undo system
- **Custom Commands**: Users can teach the AI new command patterns

## 📁 Project Structure

```
blender_ai_conductor/
├── __init__.py                 # Add-on registration and preferences
├── operators/                  # Blender operators
│   ├── ai_operators.py         # AI command execution
│   ├── ui_operators.py         # UI interaction handlers
│   └── mcp_operators.py        # MCP protocol handlers
├── panels/                     # UI panels
│   └── main_panel.py           # Main interface panel
├── mcp/                        # MCP implementation
│   ├── client.py               # MCP client for AI services
│   ├── server.py               # MCP server for Blender control
│   └── protocol.py             # Protocol definitions
├── ai/                         # AI integration
│   ├── providers.py            # AI provider abstractions
│   ├── commands.py             # Command processing
│   └── context.py              # Scene context management
├── utils/                      # Utilities
│   ├── scene_utils.py          # Scene manipulation utilities
│   ├── ui_utils.py             # UI helper functions
│   └── validation.py           # Input validation and safety
└── templates/                  # Pre-built templates
    └── scene_templates.py      # Scene templates
```

## 🛠️ Installation

### Prerequisites
- Blender 4.2 or higher
- Python 3.10+ (included with Blender)
- AI service API key (OpenAI, Anthropic, or local Ollama setup)

### Manual Installation
1. Download or clone this repository
2. Copy the `blender_ai_conductor` folder to your Blender add-ons directory:
   - **Windows**: `%APPDATA%\Blender Foundation\Blender\4.2\scripts\addons\`
   - **macOS**: `~/Library/Application Support/Blender/4.2/scripts/addons/`
   - **Linux**: `~/.config/blender/4.2/scripts/addons/`
3. Open Blender and go to Edit → Preferences → Add-ons
4. Search for "AI Conductor" and enable the add-on
5. Configure your AI provider in the add-on preferences

### Package Installation
```bash
# Install as Blender add-on package
pip install blender-ai-conductor
```

## ⚙️ Configuration

### AI Provider Setup

#### OpenAI GPT
1. Get API key from [OpenAI](https://platform.openai.com/api-keys)
2. In Blender Preferences → Add-ons → AI Conductor:
   - Set Provider: "OpenAI GPT"
   - Enter your API key
   - Choose model (e.g., "gpt-4")

#### Anthropic Claude
1. Get API key from [Anthropic](https://console.anthropic.com/)
2. In Blender Preferences → Add-ons → AI Conductor:
   - Set Provider: "Anthropic Claude"
   - Enter your API key
   - Choose model (e.g., "claude-3-sonnet-20240229")

#### Local Ollama
1. Install [Ollama](https://ollama.ai/) on your system
2. Pull a model: `ollama pull llama2`
3. In Blender Preferences → Add-ons → AI Conductor:
   - Set Provider: "Ollama (Local)"
   - Set Endpoint: "http://localhost:11434"
   - Choose model (e.g., "llama2")

### MCP Configuration
- **MCP Port**: Default 3000 (change if needed)
- **Auto Execute**: Enable to skip command preview
- **Debug Mode**: Enable for detailed logging
- **Voice Control**: Enable speech-to-text (experimental)

## 🎯 Usage

### Basic Usage
1. Open Blender and find the "AI Conductor" panel in the 3D Viewport sidebar
2. Click "Send Message" to open the AI chat interface
3. Type natural language commands like:
   - "Create a red cube at position 2,0,1"
   - "Add studio lighting to the scene"
   - "Create a material with metallic surface"
   - "Animate the cube to move from left to right"

### Advanced Commands
```
# Complete scene creation
"Create a cozy coffee shop interior with warm lighting"

# Batch operations
"Create 5 spheres in a circle pattern, each with different colors"

# Material and lighting
"Set up three-point lighting and apply a glass material to the selected object"

# Animation
"Create a camera fly-through animation around the scene"
```

### Template System
Use pre-built templates for quick scene setup:
- **Empty Room**: Basic room with walls and floor
- **Studio Lighting**: Professional photography setup
- **Outdoor Scene**: Natural environment with trees and terrain
- **Product Showcase**: Product photography setup
- **Architectural**: Building visualization setup

### MCP Integration
The add-on can act as both MCP client and server:
- **Client Mode**: Connect to external AI services
- **Server Mode**: Expose Blender functionality to other MCP clients

## 🔧 API Reference

### Command Structure
All AI commands follow this JSON structure:
```json
{
    "action": "create_object",
    "description": "Create a red cube",
    "parameters": {
        "type": "CUBE",
        "name": "RedCube",
        "location": [0, 0, 1],
        "material": {
            "base_color": [1, 0, 0]
        }
    }
}
```

### Available Actions
- `create_object`: Create mesh, light, camera objects
- `modify_object`: Transform, scale, rotate objects
- `create_material`: Create and configure materials
- `setup_lighting`: Configure scene lighting
- `create_animation`: Set up keyframes and animations
- `batch_operations`: Execute multiple commands
- `scene_template`: Apply pre-built templates
- `camera_setup`: Position and configure cameras
- `render_settings`: Configure render parameters

### Python API
```python
# Access the add-on from Python
import bpy
from blender_ai_conductor.ai.commands import CommandProcessor
from blender_ai_conductor.ai.context import SceneContext

# Create context and processor
context = bpy.context
scene_context = SceneContext(context)
processor = CommandProcessor(context, scene_context)

# Execute AI command
command = {
    "action": "create_object",
    "parameters": {"type": "CUBE", "location": [0, 0, 1]}
}
result = processor.execute_command(command)
```

## 🧪 Development

### Contributing
1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes and test thoroughly
4. Commit: `git commit -m 'Add amazing feature'`
5. Push: `git push origin feature/amazing-feature`
6. Open a Pull Request

### Testing
```bash
# Run tests (when available)
python -m pytest tests/

# Manual testing in Blender
# Load test scenes from tests/ directory
```

### Code Style
- Follow PEP 8 for Python code
- Use type hints where possible
- Document all public functions and classes
- Add logging for debugging

## 🔒 Security

### Safety Features
- Command validation and sanitization
- Dangerous operation warnings
- Rate limiting for API calls
- Sandbox mode for testing
- Audit trail for all AI operations

### Best Practices
- Never share API keys publicly
- Use environment variables for sensitive data
- Regularly update the add-on for security patches
- Monitor AI usage and costs

## 📋 Requirements

### Blender Requirements
- Blender 4.2.0 or higher
- Python 3.10+ (bundled with Blender)

### Python Dependencies
```txt
websockets>=11.0
requests>=2.28.0
aiohttp>=3.8.0
```

### Optional Dependencies
```txt
speech_recognition>=3.10.0  # For voice control
pydub>=0.25.0              # Audio processing
```

## 🐛 Troubleshooting

### Common Issues

#### "AI Provider not configured"
- Ensure you've entered a valid API key in preferences
- Check your internet connection
- Verify the API key has sufficient credits/quota

#### "MCP Connection Failed"
- Check if the MCP port is available (default 3000)
- Ensure no firewall is blocking the connection
- Try restarting the MCP server

#### "Command Execution Failed"
- Check the console output for detailed error messages
- Ensure you're in the correct Blender mode (Object, Edit, etc.)
- Try simplifying the command

### Debugging
1. Enable Debug Mode in preferences
2. Check Blender's Console (Window → Toggle System Console)
3. Look for "AI Conductor" log messages
4. Report issues with log output

## 📖 Examples

### Example Scripts
```python
# Create a complete living room scene
command = {
    "action": "create_scene",
    "parameters": {
        "type": "room",
        "description": "cozy living room with sofa and coffee table",
        "style": "modern",
        "lighting": "warm"
    }
}

# Set up product photography
command = {
    "action": "scene_template",
    "parameters": {
        "template": "PRODUCT_SHOWCASE",
        "backdrop_color": [1, 1, 1],
        "lighting_intensity": 150
    }
}
```

### Video Tutorials
- [Getting Started with AI Conductor](https://www.loviz.de)
- [Advanced Scene Creation](https://www.loviz.de/about.html)
- [MCP Integration Guide](https://www.loviz.de)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Support

- **Issues**: [GitHub Issues](https://github.com/blend-intelligence/ai-conductor/issues)
- **Discussions**: [GitHub Discussions](https://github.com/blend-intelligence/ai-conductor/discussions)
- **Documentation**: [Full Documentation](https://www.loviz.de)

## 🙏 Acknowledgments

- Blender Foundation for the amazing open-source 3D software
- OpenAI and Anthropic for AI API access
- The Blender community for inspiration and feedback
- Contributors and testers who made this project possible

## 🔮 Roadmap

### Version 1.1 (Coming Soon)
- [ ] Enhanced voice control with better speech recognition
- [ ] Real-time collaboration features
- [ ] Advanced animation templates
- [ ] Integration with more AI providers

### Version 1.2 (Future)
- [ ] Visual node editor for AI commands
- [ ] Machine learning for personalized suggestions
- [ ] Plugin system for custom AI behaviors
- [ ] Mobile companion app

---

**Made with ❤️ by the Blend Intelligence Team**

*Transform your 3D workflow with the power of AI*
