# JobYaari Automation

An intelligent automation platform for job-related content discovery, categorization, and social media content generation. This system automatically monitors trending job-related topics, categorizes them using machine learning, and generates targeted content for multiple social media platforms.

## Features

- **Automated Trend Discovery**: Real-time monitoring of job-related trending topics from Google Trends
- **Intelligent Categorization**: Machine learning-powered classification of trends into relevant categories
- **Multi-Platform Content Generation**: Automated creation of Instagram posts, YouTube content, and blog articles
- **Google Sheets Integration**: Seamless data management and workflow tracking
- **n8n Workflow Automation**: Complete end-to-end automation with human approval checkpoints
- **Scalable Architecture**: Built with FastAPI for high performance and scalability

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Google Trends │ -> │  Data Collection │ -> │ Classification  │
│   Monitoring    │    │  & Storage       │    │ & Processing    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         v                       v                       v
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ Content         │ <- │ Human Approval   │ <- │ Google Sheets   │
│ Generation      │    │ Workflow        │    │ Management      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │
         v
┌─────────────────┐
│ Social Media    │
│ Publishing      │
└─────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.12+
- Google Cloud Project with Sheets API enabled
- Groq API key for machine learning processing
- n8n instance for workflow automation

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/yourusername/jobyaari-automation.git
   cd jobyaari-automation
   ```

2. **Set up Python environment**

   ```bash
   python -m venv enviornment
   # Windows
   .\enviornment\Scripts\activate
   # Linux/Mac
   source enviornment/bin/activate
   ```

3. **Install dependencies**

   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. **Configure environment variables**

   ```bash
   cp .env.example .env
   # Edit .env with your API keys and configuration
   ```

5. **Set up Google Sheets**
   - Create a new Google Sheet
   - Add a worksheet named "TrendsTracking"
   - Share the sheet with your service account email
   - Add the sheet ID to your .env file

### Configuration

#### Environment Variables

Create a `.env` file in the `backend/` directory:

```env
# Core API Configuration
GROQ_API_KEY=your_groq_api_key_here
GOOGLE_SHEETS_ID=your_google_sheet_id
GOOGLE_CREDENTIALS_FILE=app/service_account.json

# Application Settings
DEBUG=false
API_HOST=localhost
API_PORT=8000

# Google Trends Configuration
GOOGLE_TRENDS_REGION=IN
GOOGLE_TRENDS_LANGUAGE=en

# Automation Settings
AUTOMATION_SCHEDULE=0 9 * * *
MAX_CONTENT_ITEMS=10
```

#### Google Sheets Setup

1. **Create service account**:

   - Go to Google Cloud Console
   - Enable Google Sheets API
   - Create service account credentials
   - Download JSON file and save as `backend/app/service_account.json`

2. **Set up spreadsheet**:
   - Create new Google Sheet
   - Add worksheet named "TrendsTracking"
   - Add headers: `Keyword | Timestamp | Growth | SearchVolume | SourceURL | Region | Status | Category | Confidence | ContentLinks | Reason`

## Running the Application

### Start the Backend Server

1. **Activate environment** (if not already active):

   ```bash
   cd backend
   .\enviornment\Scripts\activate  # Windows
   source enviornment/bin/activate  # Linux/Mac
   ```

2. **Start the FastAPI server**:

   ```bash
   uvicorn app.main:app --host localhost --port 8000 --reload
   ```

3. **Access the application**:
   - API: http://localhost:8000
   - Interactive Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/status

### API Endpoints

#### Core Endpoints

- `GET /status` - Application health check
- `GET /collect-trends` - Collect Google Trends data
- `POST /collect-trends` - Collect trends with custom parameters
- `POST /run-gpt1` - Run categorization agent
- `POST /run-gpt2` - Run content generation agent

#### Usage Examples

```bash
# Health check
curl http://localhost:8000/status

# Collect trends data
curl -X POST http://localhost:8000/collect-trends \
  -H "Content-Type: application/json" \
  -d '{"keywords": ["jobs", "hiring"], "region": "IN"}'

# Run categorization
curl -X POST http://localhost:8000/run-gpt1 \
  -H "Content-Type: application/json" \
  -d '{"data": "job market trends data"}'
```

## n8n Workflow Automation

### Import Workflow

1. **Open n8n instance**
2. **Import workflow** from `n8n_workflow_complete.json`
3. **Configure credentials** (if needed)
4. **Activate workflow**

### Workflow Features

- **Daily automation** at 9:00 AM
- **Manual trigger** via webhook
- **Human approval** checkpoints
- **Error handling** and notifications
- **Status tracking** and reporting

### Workflow Nodes

1. **Schedule Trigger**: Daily cron job
2. **Manual Trigger**: Webhook for on-demand execution
3. **Data Collection**: Calls backend API endpoints
4. **Approval Gate**: Human review checkpoint
5. **Content Generation**: AI processing pipeline
6. **Publishing**: Multi-platform content distribution

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings management
│   ├── service_account.json # Google API credentials
│   ├── agents/              # AI processing agents
│   │   ├── gpt1_categorizer.py
│   │   └── gpt2_contentgen.py
│   ├── collectors/          # Data collection modules
│   │   ├── google_trends.py
│   │   └── serp_search.py
│   ├── services/            # External integrations
│   │   ├── sheets_service.py
│   │   └── drive_service.py
│   ├── publishers/          # Social media publishing
│   │   ├── instagram_publisher.py
│   │   └── youtube_publisher.py
│   └── utils/               # Utility functions
├── requirements.txt         # Python dependencies
└── .env                    # Environment configuration
```

## Deployment

### Local Development

1. Follow installation and configuration steps
2. Start backend server
3. Import n8n workflow
4. Test endpoints and automation

### Production Deployment

1. **Environment Setup**:

   - Set `DEBUG=false` in .env
   - Use production Google Sheets
   - Configure production API keys

2. **Security**:

   - Rotate API keys regularly
   - Use environment-specific credentials
   - Enable authentication in production

3. **Monitoring**:
   - Monitor Google Sheets for data collection
   - Track API usage and rate limits
   - Set up alerts for automation failures

## Troubleshooting

### Common Issues

1. **Environment Variables Not Found**:

   - Verify .env file location in backend/ directory
   - Check all required variables are set
   - Restart application after changes

2. **Google Sheets Permission Errors**:

   - Verify service account email has Editor access
   - Check worksheet name is "TrendsTracking"
   - Validate service_account.json file path

3. **API Connection Issues**:
   - Verify API keys are valid and active
   - Check network connectivity
   - Review rate limiting and quotas

### Debug Mode

Enable detailed logging by setting in .env:

```env
DEBUG=true
```

### Support

For issues and questions:

- Check existing issues in repository
- Review API documentation at /docs endpoint
- Verify all prerequisites are met

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

Fine-tune AI behavior by editing:

- `prompts/gpt1_prompt.txt` - Categorization instructions
- `prompts/gpt2_prompt.txt` - Content generation guidelines

### Platform Optimization

Each social media platform has specific optimization settings:

- Character limits
- Hashtag strategies
- Emoji usage
- Content formatting

## 🔒 Security

- API keys stored in environment variables
- Google Service Account authentication
- Rate limiting on external API calls
- Input validation and sanitization

## 🚀 Deployment

### Local Development

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Production Deployment

```bash
# Using Docker (create Dockerfile as needed)
docker build -t jobyaari-automation .
docker run -p 8000:8000 jobyaari-automation

# Or using a production ASGI server
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

## 📈 Roadmap

- [ ] Web-based admin dashboard
- [ ] Advanced analytics and reporting
- [ ] Machine learning for content optimization
- [ ] Multi-language support
- [ ] Additional social media platforms
- [ ] Real-time notification system
- [ ] Advanced job matching algorithms

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🛠️ Troubleshooting

### Common Issues

1. **API Rate Limits**

   - Implement retry logic with exponential backoff
   - Consider using multiple API keys

2. **Google API Authentication**

   - Verify service account permissions
   - Check API enablement in Google Cloud Console

3. **Content Generation Issues**
   - Verify OpenAI API key and quota
   - Check prompt formatting

### Support

For technical support or questions:

- Create an issue in the repository
- Check the documentation in the `docs/` directory
- Review the demo script for usage examples

## 📞 Contact

Project Link: [https://github.com/your-username/jobyaari-automation](https://github.com/your-username/jobyaari-automation)

---

**Built with ❤️ for the job seeker community**
