# Medicare Appeal Simulator

After Medicare denial, AI simulates the debate process between patient/hospital vs insurance, generates appeal strategies, and helps hospitals improve appeal success rates.

## Project Introduction

In daily hospital医保 work, there are often challenges dealing with denial notifications. Medicare denial notices are often brief and vague, requiring hospitals to spend significant time analyzing denial reasons, finding evidence, and drafting appeal materials.

**Medicare Appeal Simulator** automates this process using AI technology:

- **Intelligent Parsing**: Automatically extracts key information and denial reasons from denial notices
- **Rule Matching**: Matches against a医保 policy rule library to identify potential appeal entry points
- **Evidence Extraction**: Automatically extracts relevant evidence records from electronic medical records
- **Strategy Generation**: Generates complete appeal strategies including rebuttal arguments, evidence chains, and appeal steps
- **Debate Simulation**: AI simulates医保 reviewers for interactive debate training

## Core Features

| Feature | Description |
|---------|-------------|
| Denial Notice Parsing | Supports automatic parsing of denial notices in text, PDF, CSV, and Excel formats |
| Rule Matching Engine | Keyword and rule-based denial reason matching, supporting multi-level and fuzzy matching |
| LLM Deep Analysis | Uses large language models for semantic analysis and medical explanations |
| Evidence Extraction & Matching | Automatically extracts related evidence from EMR and generates evidence chain reports |
| Historical Case Retrieval | Builds a historical appeal case library with vector/keyword search support |
| Appeal Strategy Generation | Combines rules + LLM + historical cases to generate optimized appeal strategies |
| Debate Simulation Training | AI simulates医保 reviewers for interactive debate training |
| Web Application Interface | Provides a user-friendly web interface for file upload and result display |
| REST API | Provides standard REST API for integration with other systems |

## Installation Steps

### 1. Clone or Extract Project

```bash
cd medicare-appeal-simulator
```

### 2. Create Virtual Environment (Recommended)

```bash
# Python 3.8+
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and fill in necessary configurations:

```bash
cp .env.example .env
# Edit .env file, fill in API Key and other configurations
```

### 5. Initialize Database (Optional)

If using SQLite for persistence:

```bash
python src/storage/init_db.py
```

## Usage

### CLI Usage

#### 1. Generate Appeal Strategy

```bash
python bin/claim_appeal.py --input data/mock_data/deny_notice.pdf --output results/strategy
```

#### 2. Start Debate Simulation

```bash
python bin/claim_appeal.py --mode debate --input data/mock_data/deny_notice.pdf
```

#### 3. View Help

```bash
python bin/claim_appeal.py --help
```

### Web Application

Start the web server:

```bash
python -m webapp.app
```

Then access in browser: http://localhost:5000

## Project Structure

```
medicare-appeal-simulator/
├── bin/                      # CLI entry points
│   └── claim_appeal.py
├── data/
│   ├── mock_data/           # Mock data
│   ├── policy_rules/        #医保 policy rule library
│   └── examples/            # Example data
├── docs/                     # Documentation
│   ├── api.md              # API documentation
│   ├── installation.md     # Installation guide
│   └── quickstart.md       # Quick start guide
├── scripts/                  # Auxiliary scripts
│   ├── demo.sh             # Demo script
│   └── run_tests.sh        # Test script
├── src/                      # Source code
│   ├── analyzer/           # Analysis engine
│   │   ├── rule_matcher.py
│   │   ├── llm_analyzer.py
│   │   └── evidence_extractor.py
│   ├── generator/          # Strategy generator
│   │   ├── strategy_builder.py
│   │   └── debate_simulator.py
│   ├── parser/             # File parser
│   │   ├── text_parser.py
│   │   └── pdf_parser.py
│   ├── storage/            # Data storage
│   │   ├── case_store.py
│   │   └── models.py
│   └── utils/              # Utility functions
│       └── logger.py
├── tests/                    # Test code
│   ├── integration/        # Integration tests
│   └── test_*.py          # Unit tests
├── webapp/                   # Web application
│   ├── routes/             # Routes
│   ├── templates/          # Templates
│   └── api/                # API routes
├── requirements.txt
├── .env.example
└── README.md
```

## Configuration

### API Key Configuration

Configure at least one LLM API in `.env`:

```env
# OpenAI
OPENAI_API_KEY=sk-your-key
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# Anthropic
ANTHROPIC_API_KEY=sk-your-key
ANTHROPIC_MODEL=claude-3-opus-20240229

# Ollama (Local)
OLLAMA_API_BASE=http://localhost:11434
OLLAMA_MODEL=llama3
```

### Database Configuration

```env
DATABASE_URL=sqlite:///data/app.db
```

## Frequently Asked Questions

### Basic Usage

#### Q: How to add custom医保 rules?

A: Create a JSON file in the `data/policy_rules/` directory, referencing the existing rule format.

#### Q: What denial notice formats are supported?

A: Supports PDF, TXT, CSV, and Excel formats. Native electronic PDFs are recommended.

#### Q: What if LLM calls fail?

A: The program will automatically retry 3 times. If it still fails, it falls back to rule-matching mode.

### Configuration Issues

#### Q: How to configure local LLM (Ollama)?

A: After installing Ollama, configure in `.env`:
```
OLLAMA_API_BASE=http://localhost:11434/v1
OLLAMA_MODEL=llama3:8b
```

#### Q: Can I use the system without LLM?

A: Yes. The system will automatically fall back to pure rule-matching mode. Functionality is not affected, but deep analysis capability is limited.

#### Q: How to configure WebSocket proxy?

A: Add to `.env`:
```
HTTP_PROXY=http://localhost:7890
HTTPS_PROXY=https://localhost:7890
```

### Performance Issues

#### Q: Why is PDF parsing slow?

A: PDF parsing requires extraction and OCR processing, which is normal. Suggestions:
- Use native electronic PDFs (not scanned)
- Keep file size under 10MB
- First run will warm up, subsequent runs will be faster

#### Q: How to improve LLM response speed?

A: Suggestions:
- Use smaller models (e.g., gpt-3.5-turbo)
- Reduce context length
- Use local Ollama (avoid network latency)

### Technical Questions

#### Q: How to change web application port?

A: Add to `.env`:
```
FLASK_PORT=8080
```

#### Q: Where is data stored?

A:
- SQLite database: `data/app.db`
- Upload records: `upload_history` table
- Debate records: `debate_sessions` table

#### Q: How to backup data?

A: Directly copy the database file in `data/` and rules files in `data/policy_rules/`.

### Development Questions

#### Q: How to run tests?

A:
```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_parser.py
```

#### Q: How to contribute code?

A:
1. Fork the project
2. Create a feature branch
3. Write code and tests
4. Submit a Pull Request

---

## Documentation

- **Detailed Installation Guide**: `docs/installation.md`
- **Configuration Guide**: `docs/configuration.md`
- **Quick Start**: `docs/quickstart.md`
- **API Documentation**: `docs/api.md`
- **Example Data**: `docs/examples/`

---

## Support Author

If you find this project helpful, welcome to support with a tip!
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Coin | Address |
|------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
