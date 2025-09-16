# JobYaari Automation - Test Suite

This directory contains the organized test files for the JobYaari Automation project.

## Test Files

### `test_integration.py`

- **Purpose**: Comprehensive integration tests for the entire system
- **Coverage**: Tests all collectors, agents, services, and publishers
- **Type**: Unit tests with mocking
- **Usage**: `python -m pytest tests/test_integration.py`

### `test_google_trends_scraping.py`

- **Purpose**: Tests the real Google Trends web scraping functionality
- **Coverage**: Web scraping, data extraction, fallback mechanisms
- **Type**: Live integration test (makes real web requests)
- **Usage**: `python tests/test_google_trends_scraping.py`
- **Note**: Tests actual Google Trends scraping - requires internet connection

### `test_api_endpoints.py`

- **Purpose**: Tests the FastAPI application endpoints
- **Coverage**: API endpoints, request/response handling
- **Type**: API integration test
- **Usage**: `python tests/test_api_endpoints.py`
- **Note**: Requires the FastAPI server to be running (`python main.py`)

## Running Tests

### Individual Tests

```bash
# Test Google Trends scraping
python tests/test_google_trends_scraping.py

# Test API endpoints (requires server running)
python tests/test_api_endpoints.py

# Test integration (unit tests)
python -m pytest tests/test_integration.py
```

### All Tests

```bash
# Run all unit tests
python -m pytest tests/

# Run specific test file
python -m pytest tests/test_integration.py -v
```

## Test Data

- **Real Data**: `test_google_trends_scraping.py` fetches real trending data from Google
- **Mock Data**: `test_integration.py` uses mocked responses for consistent testing
- **API Testing**: `test_api_endpoints.py` tests live API responses

## Notes

- Tests that make external API calls may occasionally fail due to network issues
- Google Trends scraping tests use rate limiting to respect Google's servers
- API endpoint tests require the main application to be running
