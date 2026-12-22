[![pipeline success](https://woodpecker.06222001.xyz/api/badges/10/status.svg)](https://woodpecker.06222001.xyz/repos/10)

# Auxos Cloud FastAPI

A simple, barebones API to quickly expose data from your Auxos inverter through a FastAPI interface.

## Features

- 🔋 **Real-time Inverter Data**: Fetch current inverter status and information
- 📊 **Analytics Data**: Access time-series energy production data
- 📈 **Inverter Reports**: Get detailed analytics reports from your Auxos inverter
- 🚀 **Docker Ready**: Pre-configured for containerized deployment

## Requirements

- Python 3.13 or higher
- [uv](https://docs.astral.sh/uv/) (for dependency management)
- Docker & Docker Compose (for containerized deployment)
- Auxos Cloud account with inverter credentials

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd auxoscloud_fastapi
```

#### Enable the git pre-commit hook (optional)

The repo ships a pre-commit hook in `.githooks/pre-commit` that runs `isort .` and
`ruff format .` before every commit (and re-stages whatever they changed). Git does
not pick it up automatically — `core.hooksPath` is local config and git will not run
anything on clone — so opt in once per clone:

```bash
git config core.hooksPath .githooks
```

To check it is active, or turn it off again:

```bash
git config --get core.hooksPath   # prints .githooks when enabled
git config --unset core.hooksPath # disable
```

The hook is a convenience only — CI (`.woodpecker/.lint.yml`) is what actually gates
formatting, so a commit made without the hook is still fine.

### 2. Environment Setup

Create a `.env` file in the project root with your Auxos credentials:

```env
# Auxos API Configuration
AUXSOL_AUTH_USER=your-email@example.com
AUXSOL_AUTH_PASSWORD=your-password
AUXSOL_INVERTER_ID=your-inverter-id
AUXSOL_INVERTER_SN=your-inverter-serial-number

# Optional: API Configuration
AUXSOL_BASE_URL=https://eu.auxsolcloud.com/auxsol-api
AUXSOL_HOME_URL=https://www.auxsolcloud.com

# Server Configuration
BACKEND_PORT=8000

VERSION=latest
```

### 3. Running Locally

#### Using Python

```bash
# Install dependencies
uv sync

# Run the server
uv run fastapi dev --host 0.0.0.0
```

The API will be available at `http://localhost:8000`

#### Using Docker Compose

```bash
docker-compose up
```

## Troubleshooting

### Connection Issues

- Verify your Auxos credentials in the `.env` file
- Check that your inverter ID and serial number are correct
- Ensure the Auxos API is accessible from your network


