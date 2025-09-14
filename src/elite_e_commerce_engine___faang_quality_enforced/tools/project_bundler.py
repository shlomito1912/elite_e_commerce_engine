from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type, Dict, Any
import json

class ProjectBundlerInput(BaseModel):
    """Input schema for Project Bundler Tool."""
    code_files: Dict[str, str] = Field(
        ..., 
        description="Dictionary mapping filenames to their content (e.g., {'main.py': 'print(\"hello\")', 'utils.py': 'def helper(): pass'})"
    )
    project_name: str = Field(
        ..., 
        description="Name of the project for templates and documentation"
    )
    project_type: str = Field(
        default="python", 
        description="Type of project (python, javascript, java, etc.) for appropriate templates"
    )
    description: str = Field(
        default="", 
        description="Brief description of the project for README generation"
    )
    include_docker: bool = Field(
        default=True, 
        description="Whether to include Docker configuration files"
    )

class ProjectBundlerTool(BaseTool):
    """Tool for creating complete project structure representations with template files and organized content."""

    name: str = "project_bundler"
    description: str = (
        "Creates a comprehensive project structure representation including template files "
        "(README, .gitignore, Docker files, etc.) and organizes all content into a logical "
        "directory structure. Returns structured text showing exactly what files should be "
        "created and their contents without actually creating files."
    )
    args_schema: Type[BaseModel] = ProjectBundlerInput

    def _generate_readme(self, project_name: str, project_type: str, description: str, code_files: Dict[str, str]) -> str:
        """Generate README.md content."""
        setup_instructions = {
            "python": """## Setup Instructions

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd {project_name}
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the application:
   ```bash
   python main.py
   ```""",
            "javascript": """## Setup Instructions

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd {project_name}
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Run the application:
   ```bash
   npm start
   ```""",
            "java": """## Setup Instructions

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd {project_name}
   ```

2. Build the project:
   ```bash
   ./mvnw clean compile
   ```

3. Run the application:
   ```bash
   ./mvnw spring-boot:run
   ```"""
        }

        files_section = "## Project Files\n\n"
        for filename in code_files.keys():
            files_section += f"- `{filename}`: Application file\n"

        return f"""# {project_name}

{description if description else f"A {project_type} project with organized structure and configuration files."}

{setup_instructions.get(project_type, setup_instructions["python"]).format(project_name=project_name)}

{files_section}

## Project Structure

{project_name}/
├── src/
│   └── (application files)
├── config/
│   └── (configuration files)
├── docker/
│   └── (Docker configuration)
├── README.md
├── .gitignore
└── requirements.txt (or package.json/pom.xml)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

This project is licensed under the MIT License.
"""

    def _generate_gitignore(self, project_type: str) -> str:
        """Generate .gitignore content based on project type."""
        common = """# IDE and Editor files
.vscode/
.idea/
*.swp
*.swo
*~

# OS generated files
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# Environment variables
.env
.env.local
.env.development.local
.env.test.local
.env.production.local

# Logs
logs
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*

# Runtime data
pids
*.pid
*.seed
*.pid.lock
"""

        type_specific = {
            "python": """
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual environments
venv/
env/
ENV/
env.bak/
venv.bak/

# Pytest
.pytest_cache/
.coverage
htmlcov/

# Jupyter Notebook
.ipynb_checkpoints
""",
            "javascript": """
# Node.js
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.npm
.eslintcache

# Build outputs
build/
dist/
out/

# Next.js
.next/
out/

# Nuxt.js
.nuxt/
dist/
""",
            "java": """
# Java
*.class
*.jar
*.war
*.ear
*.zip
*.tar.gz
*.rar

# Maven
target/
pom.xml.tag
pom.xml.releaseBackup
pom.xml.versionsBackup
pom.xml.next
release.properties
dependency-reduced-pom.xml
buildNumber.properties
.mvn/timing.properties

# Gradle
.gradle
build/
gradle-app.setting
!gradle-wrapper.jar
.gradletasknamecache
"""
        }

        return common + type_specific.get(project_type, type_specific["python"])

    def _generate_dockerfile(self, project_name: str, project_type: str) -> str:
        """Generate Dockerfile content."""
        dockerfiles = {
            "python": f"""FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/
COPY config/ ./config/

EXPOSE 8000

CMD ["python", "src/main.py"]
""",
            "javascript": f"""FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci --only=production

COPY src/ ./src/
COPY config/ ./config/

EXPOSE 3000

USER node

CMD ["npm", "start"]
""",
            "java": f"""FROM openjdk:17-jdk-slim

WORKDIR /app

COPY target/{project_name}-*.jar app.jar

EXPOSE 8080

CMD ["java", "-jar", "app.jar"]
"""
        }

        return dockerfiles.get(project_type, dockerfiles["python"])

    def _generate_docker_compose(self, project_name: str) -> str:
        """Generate docker-compose.yml content."""
        return f"""version: '3.8'

services:
  {project_name.lower().replace(' ', '-')}:
    build: .
    ports:
      - "8000:8000"
    environment:
      - NODE_ENV=production
    volumes:
      - ./config:/app/config:ro
    restart: unless-stopped

  # Add additional services as needed (database, cache, etc.)
  # redis:
  #   image: redis:alpine
  #   restart: unless-stopped
"""

    def _generate_config_files(self, project_type: str) -> Dict[str, str]:
        """Generate configuration files."""
        config_files = {}
        
        if project_type == "python":
            config_files["requirements.txt"] = """# Core dependencies
requests>=2.31.0
pydantic>=2.0.0

# Development dependencies
pytest>=7.0.0
black>=23.0.0
flake8>=6.0.0

# Optional: Add your specific dependencies here
"""
            config_files["config/settings.py"] = """import os
from typing import Optional

class Settings:
    \"\"\"Application settings.\"\"\"
    
    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # Server
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    
    # Add your configuration variables here
    
settings = Settings()
"""

        elif project_type == "javascript":
            config_files["package.json"] = """{
  "name": "project-name",
  "version": "1.0.0",
  "description": "Project description",
  "main": "src/index.js",
  "scripts": {
    "start": "node src/index.js",
    "dev": "nodemon src/index.js",
    "test": "jest",
    "lint": "eslint src/"
  },
  "dependencies": {
    "express": "^4.18.0"
  },
  "devDependencies": {
    "nodemon": "^3.0.0",
    "jest": "^29.0.0",
    "eslint": "^8.0.0"
  }
}"""
            config_files["config/config.js"] = """module.exports = {
  development: {
    port: process.env.PORT || 3000,
    host: process.env.HOST || 'localhost',
    debug: true
  },
  production: {
    port: process.env.PORT || 3000,
    host: process.env.HOST || '0.0.0.0',
    debug: false
  }
};
"""

        elif project_type == "java":
            config_files["pom.xml"] = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    
    <groupId>com.example</groupId>
    <artifactId>project-name</artifactId>
    <version>1.0.0</version>
    <packaging>jar</packaging>
    
    <properties>
        <maven.compiler.source>17</maven.compiler.source>
        <maven.compiler.target>17</maven.compiler.target>
        <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    </properties>
    
    <dependencies>
        <!-- Add your dependencies here -->
    </dependencies>
</project>"""
            config_files["config/application.properties"] = """# Server configuration
server.port=8080
server.host=0.0.0.0

# Application configuration
app.name=Project Name
app.version=1.0.0

# Add your configuration properties here
"""

        return config_files

    def _organize_directory_structure(self, project_name: str, code_files: Dict[str, str], 
                                    config_files: Dict[str, str], readme: str, gitignore: str,
                                    dockerfile: str, docker_compose: str) -> Dict[str, Any]:
        """Organize all files into a logical directory structure."""
        structure = {
            "project_root": project_name,
            "directories": {
                "src": {
                    "description": "Source code files",
                    "files": {}
                },
                "config": {
                    "description": "Configuration files",
                    "files": {}
                },
                "docker": {
                    "description": "Docker configuration",
                    "files": {
                        "Dockerfile": dockerfile,
                        "docker-compose.yml": docker_compose
                    }
                }
            },
            "root_files": {
                "README.md": readme,
                ".gitignore": gitignore
            }
        }

        # Add code files to src directory
        for filename, content in code_files.items():
            structure["directories"]["src"]["files"][filename] = content

        # Add config files
        for filename, content in config_files.items():
            if "/" in filename:
                # Handle nested config files
                parts = filename.split("/")
                if parts[0] == "config":
                    structure["directories"]["config"]["files"][parts[1]] = content
            else:
                structure["root_files"][filename] = content

        return structure

    def _run(self, code_files: Dict[str, str], project_name: str, project_type: str = "python", 
            description: str = "", include_docker: bool = True) -> str:
        """Execute the project bundler tool."""
        try:
            # Generate template files
            readme = self._generate_readme(project_name, project_type, description, code_files)
            gitignore = self._generate_gitignore(project_type)
            config_files = self._generate_config_files(project_type)
            
            # Generate Docker files if requested
            dockerfile = ""
            docker_compose = ""
            if include_docker:
                dockerfile = self._generate_dockerfile(project_name, project_type)
                docker_compose = self._generate_docker_compose(project_name)

            # Organize into directory structure
            structure = self._organize_directory_structure(
                project_name, code_files, config_files, readme, 
                gitignore, dockerfile, docker_compose
            )

            # Create formatted output
            output = []
            output.append(f"# Complete Project Bundle: {project_name}")
            output.append("=" * 50)
            output.append("")
            
            # Project overview
            output.append("## Project Overview")
            output.append(f"- Project Name: {project_name}")
            output.append(f"- Project Type: {project_type}")
            output.append(f"- Description: {description or 'No description provided'}")
            output.append(f"- Include Docker: {include_docker}")
            output.append(f"- Total Files: {len(code_files) + len(config_files) + len(structure['root_files']) + (2 if include_docker else 0)}")
            output.append("")

            # Directory structure visualization
            output.append("## Directory Structure")
            output.append("```")
            output.append(f"{project_name}/")
            
            # Root files
            for filename in structure["root_files"].keys():
                output.append(f"├── {filename}")
            
            # Directories
            for dir_name, dir_info in structure["directories"].items():
                if dir_info["files"]:  # Only show directories with files
                    output.append(f"├── {dir_name}/")
                    files = list(dir_info["files"].keys())
                    for i, filename in enumerate(files):
                        prefix = "│   ├── " if i < len(files) - 1 else "│   └── "
                        output.append(f"{prefix}{filename}")
            
            output.append("```")
            output.append("")

            # File contents
            output.append("## File Contents")
            output.append("")

            # Root files
            for filename, content in structure["root_files"].items():
                output.append(f"### {filename}")
                output.append("```")
                output.append(content.strip())
                output.append("```")
                output.append("")

            # Directory files
            for dir_name, dir_info in structure["directories"].items():
                if dir_info["files"]:
                    output.append(f"### {dir_name}/ - {dir_info['description']}")
                    output.append("")
                    
                    for filename, content in dir_info["files"].items():
                        output.append(f"#### {dir_name}/{filename}")
                        output.append("```")
                        output.append(content.strip())
                        output.append("```")
                        output.append("")

            # JSON structure for programmatic use
            output.append("## JSON Structure (for programmatic use)")
            output.append("```json")
            output.append(json.dumps(structure, indent=2))
            output.append("```")

            return "\n".join(output)

        except Exception as e:
            return f"Error creating project bundle: {str(e)}"