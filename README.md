# Complete README for Resume Ranking MCP Server (STDIO Transport)

## Project Overview

The **Resume Ranking MCP Server** is a sophisticated Model Context Protocol (MCP) server that provides intelligent resume analysis and ranking capabilities directly integrated with Claude Desktop. Built using the STDIO transport protocol, this server enables HR professionals and recruiters to efficiently evaluate multiple resumes against job descriptions with AI-powered analysis.

## Key Features

### 🔍 **Advanced Resume Analysis**
- **Bulk Resume Processing**: Analyze multiple resumes simultaneously against a single job description
- **Single Resume Analysis**: Detailed analysis of individual resumes with comprehensive scoring
- **Semantic Similarity Analysis**: AI-powered text similarity between job descriptions and resumes
- **Multi-format Support**: PDF, DOC, and DOCX file processing

### 🧠 **Intelligent Scoring System**
- **Composite Scoring**: Combines semantic similarity, skill matching, and experience weighting
- **Score Inflation**: Automatically scales top candidates to 89-92% range for better differentiation
- **Configurable Weights**: Customizable scoring parameters for different hiring priorities
- **Skill Intersection Analysis**: Precise matching of required vs. candidate skills

### 📊 **Professional Output**
- **CSV Export**: Automatically generated results files with rankings and detailed metrics
- **Contact Information Extraction**: Automatic parsing of emails, phone numbers, LinkedIn, and GitHub profiles
- **Ranked Results**: Candidates sorted by final inflated scores for easy decision-making
- **Comprehensive Metrics**: Semantic scores, skill scores, experience scores, and match counts

### 🚀 **Enterprise-Ready Features**
- **Modern Document Processing**: Docling-powered PDF conversion with OCR capabilities
- **Fallback Mechanisms**: Multiple text extraction methods ensure reliable processing
- **Parallel Processing**: Concurrent resume analysis for improved performance
- **Error Handling**: Robust error management with detailed logging
- **Azure OpenAI Integration**: Enterprise-grade AI analysis capabilities

## Technical Architecture

### **Core Components**
- **MCP Server Framework**: FastMCP-based STDIO transport for Claude Desktop integration
- **Document Processing**: Advanced Docling + pypdf fallback extraction pipeline
- **AI Analysis Engine**: Azure OpenAI-powered semantic analysis and skill extraction
- **Scoring Algorithm**: Multi-factor composite scoring with configurable weights
- **Data Export**: Automated CSV generation with structured results

### **Processing Pipeline**
1. **Document Ingestion**: Multi-format file support (PDF/DOC/DOCX)
2. **Text Extraction**: Docling OCR + fallback mechanisms
3. **AI Analysis**: Azure OpenAI semantic similarity and skill extraction
4. **Scoring Calculation**: Weighted composite scoring algorithm
5. **Score Inflation**: Top candidate normalization (89-92% range)
6. **Results Export**: Ranked CSV output with comprehensive metrics

## Project Structure

```
mcp-stdio/
├── README.md                           # Project documentation
├── requirements.txt                    # Python dependencies
├── .env                               # Environment configuration
├── structure.txt                      # Project structure overview
├── src/
│   ├── __init__.py
│   ├── mcp/
│   │   ├── __init__.py
│   │   ├── server.py                  # FastMCP server implementation
│   │   ├── handlers.py                # Resume analysis business logic
│   │   ├── tools.py                   # Pydantic request/response models
│   │   └── error_handler.py           # Error handling utilities
│   ├── core/
│   │   ├── __init__.py
│   │   ├── analyzers.py               # AI analysis engine
│   │   ├── parsers.py                 # Document processing pipeline
│   │   ├── basic_info.py              # Contact information extraction
│   │   └── inflation.py               # Score inflation algorithm
│   └── utils/
│       ├── __init__.py
│       └── config_manager.py          # Configuration management
├── data/
│   ├── job_descriptions/              # Job description text files
│   ├── bulk_resumes/                 # Resume files for analysis
│   └── outputs/                      # Generated CSV results
└── claude_config.json               # Claude Desktop configuration
```

## Installation and Setup

### **System Requirements**
- **Operating System**: Windows 10/11, macOS 10.15+, or Linux Ubuntu 18.04+
- **Python Version**: Python 3.10 or higher
- **Memory**: Minimum 8GB RAM (16GB recommended for large resume batches)
- **Storage**: 2GB available disk space
- **Network**: Internet connection for Azure OpenAI API access

### **Prerequisites**
- **Python 3.10+**: Download from [python.org](https://python.org)
- **Azure OpenAI Account**: Active Azure subscription with OpenAI service
- **Claude Desktop**: Latest version installed
- **Git** (optional): For version control and updates

### **Step-by-Step Installation**

#### **1. Create Project Directory**
```bash
# Create main project folder
mkdir mcp-stdio
cd mcp-stdio

# Create virtual environment
python -m venv env1

# Activate virtual environment
# Windows:
env1\Scripts\activate
# macOS/Linux:
source env1/bin/activate
```

#### **2. Install Dependencies**



**Install dependencies:**
```bash
pip install -r requirements.txt
```

#### **3. Environment Configuration**

**Create .env file:**
```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_azure_openai_api_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_MODEL=gpt-4
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# MCP Server Configuration
MCP_MAX_CONCURRENT_REQUESTS=10
MCP_REQUEST_TIMEOUT=300

# Processing Configuration
ENABLE_PARALLEL_PROCESSING=true
MAX_WORKERS=4
SEMANTIC_WEIGHT=0.4
SKILL_WEIGHT=0.4
EXPERIENCE_WEIGHT=0.2

# Logging Configuration
LOG_LEVEL=INFO
```

#### **4. Azure OpenAI Setup**

**Create Azure OpenAI Resource:**
1. Go to [Azure Portal](https://portal.azure.com)
2. Create new Azure OpenAI resource
3. Deploy GPT-4 model
4. Copy API key and endpoint to .env file

**Required Azure OpenAI Models:**
- **GPT-4**: For text analysis and skill extraction
- **text-embedding-ada-002**: For semantic similarity calculations

#### **5. Data Directory Structure**
```bash
# Create data directories
mkdir data
mkdir data/job_descriptions
mkdir data/bulk_resumes
mkdir data/outputs

# Verify directory structure
ls -la data/
```

#### **6. Claude Desktop Integration**

**Create claude_config.json:**
```json
{
  "mcpServers": {
    "resume-ranking": {
      "command": "C:\\Users\\{YOUR_USERNAME}\\Desktop\\mcp-stdio\\env1\\Scripts\\python.exe",
      "args": ["-m", "src.mcp.server"],
      "cwd": "C:\\Users\\{YOUR_USERNAME}\\Desktop\\mcp-stdio",
      "env": {
        "PYTHONPATH": "C:\\Users\\{YOUR_USERNAME}\\Desktop\\mcp-stdio",
        "PATH": "C:\\Users\\{YOUR_USERNAME}\\Desktop\\mcp-stdio\\env1\\Scripts;${PATH}"
      }
    }
  }
}
```

**Apply Claude Desktop Configuration:**
1. Open Claude Desktop
2. Go to Settings → Developer → Edit Config
3. Replace content with claude_config.json
4. Save and restart Claude Desktop

## MCP Tools Reference

### **Tool 1: analyze_resumes_bulk**
**Purpose**: Analyze multiple resumes against a job description with ranking

**Parameters**:
- `jd_file_path` (string): Path to job description text file
- `resume_folder` (string): Path to folder containing resume files
- `skill_threshold` (float, default: 0.75): Skill matching threshold (0-1)

**Output**: Ranked list of resumes with composite scores, inflated scores, and detailed metrics

**CSV Export**: `bulk_analysis_{jd_name}_{timestamp}.csv`

### **Tool 2: analyze_single_resume**
**Purpose**: Detailed analysis of individual resume against job description

**Parameters**:
- `jd_file_path` (string): Path to job description text file
- `resume_path` (string): Path to single resume file
- `skill_threshold` (float, default: 0.75): Skill matching threshold

**Output**: Comprehensive analysis with skill matching, contact info, and detailed scores

**CSV Export**: `single_analysis_{jd_name}_{resume_name}_{timestamp}.csv`

### **Tool 3: calculate_semantic_similarity_bulk**
**Purpose**: Calculate semantic similarity between job description and all resumes

**Parameters**:
- `jd_file_path` (string): Path to job description text file
- `resume_folder` (string): Path to folder containing resume files

**Output**: Resumes ranked by semantic similarity only

**CSV Export**: `semantic_similarity_{jd_name}_{timestamp}.csv`

### **Tool 4: website_faq**
**Purpose**: Answer questions about company website

**Parameters**:
- `question` (string): User's question about the website

**Output**: Website link and helpful response

### **Tool 5: health_check**
**Purpose**: Check server health and configuration status

**Parameters**: None

**Output**: Server status, configuration validation, and timestamp

## Usage Examples

### **Example 1: Bulk Resume Analysis**
```
Claude Prompt:
"Please analyze all resumes in the folder against the job description file:
- JD Path: C:\Users\adil\Desktop\mcp-stdio\data\job_descriptions\Senior_Developer.txt  
- Resume Folder: C:\Users\adil\Desktop\mcp-stdio\data\bulk_resumes\
- Use default skill threshold"

Expected Output:
- Ranked list of all candidates
- CSV file with detailed metrics
- Top candidate with inflated score 89-92%
```

### **Example 2: Single Resume Deep Dive**
```
Claude Prompt:
"Analyze this specific resume against the job description:
- JD Path: C:\Users\adil\Desktop\mcp-stdio\data\job_descriptions\Senior_Developer.txt
- Resume: C:\Users\adil\Desktop\mcp-stdio\data\bulk_resumes\john_doe_resume.pdf"

Expected Output:
- Detailed skill matching analysis
- Contact information extraction
- Comprehensive scoring breakdown
```

### **Example 3: Semantic Similarity Focus**
```
Claude Prompt:
"Calculate semantic similarity between the job description and all resumes:
- JD Path: C:\Users\adil\Desktop\mcp-stdio\data\job_descriptions\Senior_Developer.txt
- Resume Folder: C:\Users\adil\Desktop\mcp-stdio\data\bulk_resumes\"

Expected Output:
- Pure semantic similarity rankings
- Text alignment analysis
- CSV with similarity scores only
```

## Configuration Options

### **Processing Configuration**
- `ENABLE_PARALLEL_PROCESSING`: Enable concurrent resume processing
- `MAX_WORKERS`: Number of parallel processing threads
- `MCP_MAX_CONCURRENT_REQUESTS`: Maximum concurrent MCP requests

### **Scoring Weights** (Must sum to 1.0)
- `SEMANTIC_WEIGHT` (0.4): Weight for semantic similarity score
- `SKILL_WEIGHT` (0.4): Weight for skill matching score  
- `EXPERIENCE_WEIGHT` (0.2): Weight for experience alignment score

### **Azure OpenAI Settings**
- `AZURE_OPENAI_MODEL`: AI model for analysis (recommended: gpt-4)
- `AZURE_OPENAI_API_VERSION`: API version for compatibility
- `MCP_REQUEST_TIMEOUT`: Timeout for API requests (seconds)

## File Format Support

### **Job Descriptions**
- **Format**: Plain text (.txt files)
- **Location**: `data/job_descriptions/`
- **Content**: Job requirements, skills, responsibilities
- **Naming**: Descriptive names (e.g., "Senior_Developer_JD.txt")

### **Resume Files**
- **Formats**: PDF (.pdf), Microsoft Word (.doc, .docx)
- **Location**: `data/bulk_resumes/`
- **Processing**: OCR-enabled for scanned documents
- **Naming**: Any descriptive naming convention

### **Output Files**
- **Format**: CSV with UTF-8 encoding
- **Location**: `data/outputs/`
- **Content**: Rankings, scores, contact info, skills analysis
- **Auto-naming**: Includes JD name and timestamp

## Troubleshooting

### **Common Installation Issues**

**1. Python Version Compatibility**
```bash
# Check Python version
python --version
# Should be 3.10 or higher

# If wrong version, install Python 3.10+
```

**2. Virtual Environment Issues**
```bash
# Deactivate current environment
deactivate

# Remove and recreate
rm -rf env1
python -m venv env1
env1\Scripts\activate
pip install -r requirements.txt
```

**3. Azure OpenAI Connection**
```bash
# Test Azure connection
python -c "
import openai
from azure.identity import DefaultAzureCredential
print('Azure OpenAI libraries installed successfully')
"
```

**4. MCP Server Connection**
- Restart Claude Desktop completely
- Check file paths in claude_config.json
- Verify virtual environment activation
- Check server logs for errors

### **Runtime Issues**

**1. Document Processing Failures**
- Verify file formats are supported (PDF/DOC/DOCX)
- Check file permissions and accessibility
- Ensure files are not corrupted or password-protected

**2. API Rate Limiting**
- Reduce `MAX_WORKERS` in configuration
- Increase `MCP_REQUEST_TIMEOUT` value
- Check Azure OpenAI quota and usage

**3. CSV Export Issues**
- Verify write permissions to `data/outputs/`
- Check disk space availability
- Ensure folder exists and is accessible

## Performance Optimization

### **For Large Resume Batches (100+ files)**
```env
# Optimized settings for large batches
ENABLE_PARALLEL_PROCESSING=true
MAX_WORKERS=8
MCP_MAX_CONCURRENT_REQUESTS=15
MCP_REQUEST_TIMEOUT=600
```

### **For High Accuracy Requirements**
```env
# Optimized for accuracy over speed
ENABLE_PARALLEL_PROCESSING=false
MAX_WORKERS=2
MCP_MAX_CONCURRENT_REQUESTS=5
SEMANTIC_WEIGHT=0.5
SKILL_WEIGHT=0.3
EXPERIENCE_WEIGHT=0.2
```

### **Memory Optimization**
- Process resumes in smaller batches (20-30 files)
- Clear `data/outputs/` folder regularly
- Monitor system memory usage during processing

## Advanced Features

### **Custom Skill Threshold**
Adjust skill matching sensitivity:
- **0.9**: Very strict matching (exact skill alignment)
- **0.75**: Standard matching (recommended default)
- **0.5**: Lenient matching (broader skill interpretation)

### **Score Inflation Algorithm**
- Automatically scales top candidate to 89-92% range
- Proportionally adjusts all other candidates
- Maintains relative ranking while improving score differentiation

### **Contact Information Extraction**
Automatically extracts:
- **Email addresses**: Primary and secondary emails
- **Phone numbers**: Mobile and landline with formatting
- **LinkedIn profiles**: Professional social media links
- **GitHub repositories**: Development portfolios and code samples

### **Multi-format Document Support**
- **PDF**: OCR-enabled for scanned documents
- **DOC/DOCX**: Native Microsoft Word processing
- **Fallback mechanisms**: Multiple extraction methods for reliability

## Security Considerations

### **API Key Management**
- Store Azure OpenAI keys in .env file only
- Never commit .env file to version control
- Rotate API keys regularly
- Use Azure Key Vault for production deployments

### **Data Privacy**
- Resume data processed locally before API calls
- No resume content stored in Azure OpenAI
- CSV outputs contain only structured analysis results
- Implement data retention policies as required

### **Access Control**
- Restrict access to configuration files
- Secure file system permissions for data directories
- Monitor API usage and access logs
- Implement user authentication for production use

## Development and Maintenance

### **Code Structure**
- **Modular Design**: Separated concerns for easy maintenance
- **Error Handling**: Comprehensive exception management
- **Logging**: Detailed operation logging for debugging
- **Testing**: Unit tests for core functionality

### **Extension Points**
- **Custom Analyzers**: Add new resume analysis algorithms
- **Export Formats**: Extend beyond CSV (JSON, XML, PDF reports)
- **Integration APIs**: Connect to HR systems and databases
- **Custom Scoring**: Implement domain-specific scoring models

### **Version Control**
```bash
# Initialize git repository
git init
git add .
git commit -m "Initial Resume Ranking MCP Server"

# Create .gitignore
echo ".env" >> .gitignore
echo "env1/" >> .gitignore
echo "data/outputs/*.csv" >> .gitignore
```

## Support and Resources

### **Documentation**
- **MCP Protocol**: [Model Context Protocol Specification](https://modelcontextprotocol.io/)
- **FastMCP Framework**: [FastMCP Documentation](https://github.com/jlowin/fastmcp)
- **Azure OpenAI**: [Azure OpenAI Service Documentation](https://docs.microsoft.com/en-us/azure/cognitive-services/openai/)
- **Docling**: [Docling Document Processing](https://github.com/DS4SD/docling)

### **Community Resources**
- **MCP Discord**: Official Model Context Protocol community
- **GitHub Issues**: Report bugs and feature requests
- **Stack Overflow**: Technical questions and troubleshooting
- **Azure Forums**: Azure OpenAI specific support

### **Professional Services**
- Custom implementation and integration services
- Enterprise deployment and scaling consultation
- Advanced analytics and reporting features
- Training and knowledge transfer programs

## License and Legal

This project is provided under the **MIT License**, allowing for commercial and non-commercial use with proper attribution. Users are responsible for compliance with Azure OpenAI terms of service and applicable data privacy regulations.

### **Third-Party Dependencies**
All third-party libraries and services used in this project retain their respective licenses and terms of use. Review individual package licenses before commercial deployment.

### **Data Handling Compliance**
Ensure compliance with relevant regulations such as GDPR, CCPA, and other data privacy laws when processing candidate resume data. Implement appropriate data retention and deletion policies as required by your jurisdiction.

***

**Resume Ranking MCP Server** - Intelligent Resume Analysis for Modern Hiring Teams
*Powered by Azure OpenAI and Model Context Protocol*
