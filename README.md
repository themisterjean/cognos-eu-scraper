# Cognos EU Lead Scraper

Automated scraper to identify European companies likely using IBM Cognos BI, with automatic decision maker identification via Google Custom Search API.

## Coverage

**14 European Countries**: France, Germany, UK, Spain, Italy, Netherlands, Belgium, Switzerland, Austria, Sweden, Norway, Denmark, Finland, Poland

## Targeting Criteria

### Companies
- **Founded**: Before 2005
- **Size**: 200+ employees
- **Revenue**: 50M+
- **Industries**: Banking, Financial Services, Insurance, Telecom, Utilities, Manufacturing, Healthcare

### Decision Makers (Auto-detected)
- **Priority 1**: CTOs, CIOs, CDOs, DSIs, IT Directors
- **Priority 2**: Heads of IT/BI, Technology Directors
- **Priority 3**: IT Managers, BI Managers

**Multi-language support**: Searches use local job titles (French "Directeur IT", German "IT-Leiter", Swedish "IT-chef", etc.)

## Cognos Probability Scoring

Each company receives a score (0-100) based on:
- **Size** (40pts): 5000+ employees = 40pts
- **Industry** (30pts): Banking/Finance/Insurance = 30pts
- **Age** (20pts): Founded before 1990 = 20pts
- **Geography** (10pts): Strong Cognos markets (FR, DE, UK, etc.)

## Setup

### 1. Fork & Clone Repository
```bash
git clone https://github.com/YOUR_USERNAME/cognos-eu-scraper.git
cd cognos-eu-scraper
```

### 2. Add GitHub Secrets

Go to: **Settings > Secrets and variables > Actions > New repository secret**

Required secrets:
```
OPENCORPORATES_API_KEY       = your_opencorporates_key
MAKE_WEBHOOK_URL             = https://hook.eu2.make.com/your_webhook_id
GOOGLE_API_KEY               = your_google_api_key
GOOGLE_CSE_CX                = your_custom_search_engine_id
MAKE_WEBHOOK_DECISION_MAKERS = your_make_webhook_for_decision_makers
```

Optional:
```
HUNTER_API_KEY               = your_hunter_io_key (50 verifications/month free)
```

### 3. Configure Make.com

Create 2 scenarios in Make.com:

**Scenario 1**: Companies webhook > Google Sheets "Raw_Companies"
**Scenario 2**: Decision makers webhook > Google Sheets "Decision_Makers"

### 4. Google Sheets Structure

**Tab "Raw_Companies"**:
```
company_name | country | founded_year | employees | revenue | industry |
opencorporates_id | scraped_date | cognos_probability | source_url
```

**Tab "Decision_Makers"**:
```
name | title | linkedin_url | company | priority | email | email_confidence |
email_verified | company_domain | cognos_probability | company_employees |
company_country | source
```

## Usage

### Automatic Execution
Runs every **Monday at 8:00 AM UTC**

### Manual Execution
1. Go to **Actions** > **Cognos EU Lead Scraper** > **Run workflow**
2. Options:
   - **test_mode**: `true` (limit to 10 results for testing)
   - **target_country**: `FR`, `DE`, `UK`, etc. (leave empty for all countries)

## Outputs

### `leads.csv`
All qualified companies with Cognos probability scores

### `decision_makers.csv`
Decision makers automatically identified with:
- LinkedIn profile URLs
- Email patterns (firstname.lastname@company.com)
- Priority levels (1-3)
- Email confidence scores

## How It Works
```
1. OpenCorporates API  > Find companies (founded <2005, 200+ employees)
2. Cognos Scorer       > Calculate probability (0-100)
3. Filter              > Keep only score >= 60
4. Google CSE          > Search LinkedIn for decision makers (6 queries/company)
5. Email Guesser       > Generate email patterns
6. Make.com Webhooks   > Send to Google Sheets
```

## Expected Results

- **50 companies/week** > 25 with score >= 60
- **25 companies** > ~40 decision makers identified
- **40 decision makers** > ~35 with email patterns

## Local Testing
```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export OPENCORPORATES_API_KEY="your_key"
export MAKE_WEBHOOK_URL="your_webhook"
export GOOGLE_API_KEY="your_google_key"
export GOOGLE_CSE_CX="your_cse_id"
export TEST_MODE="true"
export TARGET_COUNTRY="FR"
export ENRICH_DECISION_MAKERS="true"

# Run scraper
python -m src.scraper
```

## Google API Quotas

- **OpenCorporates**: 200 requests/day (free tier)
- **Google CSE**: 100 searches/day (free tier)
- **Hunter.io**: 50 verifications/month (free tier)

**Daily usage estimate**: ~45 Google CSE queries (well within limit)

## Security Notes

- Never commit API keys
- All secrets stored in GitHub Secrets
- Logs uploaded as artifacts (30 days retention)

## Support

Created for **Meta BI** internal use - Cognos to Power BI migration prospection.

---

**Last updated**: February 2026
