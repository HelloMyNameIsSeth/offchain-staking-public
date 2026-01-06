# Off-Chain Staking

A comprehensive NFT management and staking system that synchronizes on-chain NFT ownership data with an off-chain database, calculates dynamic staking rates based on NFT traits, and manages owner distribution and coin calculations.

## Overview

This project maintains a MongoDB database of NFT ownership information and dynamically calculates staking rewards based on individual NFT traits. It integrates with multiple blockchain APIs (Moralis, OpenSea, Reservoir) to fetch real-time NFT data and keeps the local database synchronized with on-chain state.


## Features

- **Real-time Sync**: Continuously syncs NFT ownership from blockchain APIs
- **Dynamic Staking Rates**: Calculates per-NFT staking rates based on trait rarity
- **Owner Distribution**: Maintains aggregated staking information per wallet address
- **Multi-API Integration**: Combines data from Moralis, OpenSea, and Reservoir
- **Local Backup**: Supports local JSON file backup and restoration
- **Listing Detection**: Tracks listed NFTs across OpenSea and updates staking calculations
- **Raffle System**: Manages raffle orders and participant tracking
- **Activity Logging**: Records all database modifications for auditing

## Requirements

- **Python 3.8+**
- **MongoDB** (cloud or local instance)
- **API Keys**:
  - Moralis API key (for NFT owner queries)
  - OpenSea API key (for listing data)
  - Reservoir API key (for activity data)

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd offchain-staking-public
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Or install manually:

```bash
pip install pymongo python-dotenv requests pandas moralis tabulate
```

### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your actual credentials:

```env
# MongoDB Connection
MONGO_URI=mongodb+srv://username:password@cluster0.mongodb.net/StakingDB?retryWrites=true&w=majority

# API Keys
MORALIS_API_KEY=your_moralis_api_key
OPENSEA_API_KEY=your_opensea_api_key
RESERVOIR_API_KEY=your_reservoir_api_key

# Smart Contract
MORALIS_NFT_CONTRACT=YOUR CONTRACT HERE

# Collection Settings
COLLECTION_TOTAL_SUPPLY= YOUR SUPPLY
OPENSEA_PROJECT_SLUG= YOUR NFT

# Local File Paths (optional)
LOCAL_NFT_DATA_PATH=C:/Users/youruser/Desktop/json/
LOCAL_BACKUP_PATH=C:/Users/youruser/Desktop/backups/
```


## Project Structure

```
offchain-staking-public/
├── main.py                 # Entry point - orchestrates full sync process
├── owners.py              # Owner management and NFT distribution
├── parseNFT.py            # NFT parsing and trait processing
├── update.py              # Database update operations and raffle management
├── listings.py            # OpenSea listing detection and processing
├── erc1155.py             # ERC1155 token owner retrieval
├── localDataPush.py       # Local JSON file import utility
├── config.py              # Centralized configuration management
├── .env.example           # Environment variables template
├── .gitignore             # Git ignore rules
└── README.md              # This file
```

## File Descriptions

### `main.py`
- Main entry point that orchestrates the full NFT synchronization process
- Retrieves NFT owner data from Moralis API with pagination
- Compares API data with database to identify ownership changes
- Updates NFT and owner distribution databases accordingly
- Calls `updateCoins()` to recalculate staking rates

### `owners.py`
- `getDatabaseOwnersFromDatabase()` - Fetches NFT data from MongoDB
- `getDatabaseOwnersFromLocal()` - Loads NFT data from local JSON backup
- `getDistroOwners()` - Retrieves unique owner information
- `updateNFTDatabaseOwners()` - Syncs ownership changes from API
- `addAddress()` - Adds new wallet addresses to the test distribution database
- `refresh_distroDBOwners()` - Synchronizes distribution database with NFT database

### `parseNFT.py`
- `addToDatabase()` - Reads NFT JSON files and assigns trait-based staking rates
- `coinDistro()` - Builds owner distribution data from API responses
- `get_trait_amounts()` - Retrieves NFTs with specific traits
- `boost_stake_rate()` - Increases staking rates for NFTs with specific traits
- `update_stakingRate_amounts()` - Updates staking rates based on trait ownership
- `calculateMedian()` - Calculates median coins owned across all holders
- `cross_check_nfts_in_NFTDATABASE_and_OWNERDBS()` - Validates database consistency

### `update.py`
- `updateCoins()` - Updates totalCoinsOwned by summing stakingRate values
- `checkListing()` - Fetches collection activity from Reservoir API
- `removeOldRaffles()` - Identifies and manages finished raffles
- `addYourCoin()` - Increments coins owned for specified addresses
- `getLogs()` - Retrieves recent activity logs
- `checkOwnersAreCorrect()` - Validates ownership consistency

### `listings.py`
- `fetch_and_process_listings()` - Fetches OpenSea listings with pagination
- `totalListed()` - Calculates aggregate staking rates for listed NFTs
- `filter_unique_dicts()` - Removes duplicate entries from listings

### `erc1155.py`
- `getOwners()` - Retrieves owners of specific ERC1155 token IDs via Moralis API

### `localDataPush.py`
- Utility script to import local JSON backups into MongoDB
- Processes owner and NFT data from local files
- Useful for testing and data migration

### `config.py`
- Centralized configuration management
- Loads all environment variables from `.env`
- Provides default values for optional settings
- Single source of truth for API keys and database credentials

## Database Schema

### `nftdata` Collection

```json
{
  "nftID": 1,
  "traits": [
    {
      "trait_type": "Background",
      "value": "Blue",
      "rate": 0.05
    }
  ],
  "owner": "0x1234...",
  "tokenRate": 0.25,
  "listed": false,
  "totalCoinsOwned": 5.25
}
```

### `ownerdbs` Collection

```json
{
  "owner": "0x1234...",
  "nftsOwned": 5,
  "nft_ids": [1, 42, 153, 567, 899],
  "stakingRate": 1.45,
  "totalCoinsOwned": 145.50
}
```

### `raffleOrders` Collection

```json
{
  "raffleID": ObjectId("..."),
  "address": "0x1234...",
  "raffleProduct": { "_id": ObjectId("..."), ... },
  "statusOf": "Awaiting Draw",
  "numOfentries": 2
}
```

### `raffles` Collection

```json
{
  "_id": ObjectId("..."),
  "raffleName": "Early Supporter Raffle",
  "active": 1,
  "entries": [...]
}
```

## Usage

### Run Full Synchronization

```bash
python main.py
```

This will:
1. Fetch all current NFT owners from Moralis API
2. Compare with database to identify changes
3. Update NFT and owner distribution databases
4. Recalculate coin distributions

### Add a New Address

```python
from owners import addAddress

result = addAddress("0x1234567890123456789012345678901234567890")
print(result)  # {"success": True, "message": "Address Added"}
```

### Boost Staking Rate for Trait

```python
from parseNFT import boost_stake_rate

# Increase staking rate by 0.1 for all NFTs with "Legendary" rarity
boost_stake_rate("Rarity", 0.1)
```

### Get NFTs with Specific Trait

```python
from parseNFT import get_trait_amounts

nft_ids = get_trait_amounts("Your nft here")
print(nft_ids)  # [42, 153, 567, ...]
```

### Import Local Backups

```bash
python localDataPush.py
```

Imports owner and NFT data from local JSON files specified in `.env`

## Trait Staking Rates

Staking rates are assigned during initial NFT processing based on trait rarity:

Rates are cumulative - an NFT with multiple traits has its rates summed.

## API Integrations

### Moralis API
- **Endpoint**: `https://deep-index.moralis.io/api/v2/nft/{CONTRACT}/owners`
- **Usage**: Fetches current NFT owners with pagination
- **Rate Limit**: 20 requests/sec (free tier)
- **Pagination**: Uses cursor-based pagination

### OpenSea API
- **Endpoint**: `https://api.opensea.io/api/v2/listings/collection/{SLUG}/all`
- **Usage**: Fetches active listings and their staking rates
- **Pagination**: URL-based next page token

### Reservoir API
- **Endpoint**: `https://api.reservoir.tools/collections/activity/v6`
- **Usage**: Fetches collection activity (asks, sales, cancellations)
- **Parameters**: Collection address, activity types, pagination

## Security

This project contains sensitive information (API keys, database credentials). All sensitive data is stored in `.env` files which are never committed to version control.

**⚠️ Important Security Notes:**

- Never commit `.env` to version control
- Rotate API keys immediately if exposed
- Use read-only API keys in production when possible

## Development

### Adding New Traits

Edit the trait matching logic in `parseNFT.py` `addToDatabase()` function:

```python
case "New Trait Name":
    attribute.update({"rate": 0.125})
```

### Adding New Collections

Update `config.py` to add new database collection references:

```python
NEW_COLLECTION = os.getenv('NEW_COLLECTION', 'default_collection_name')
```

### Testing Database Operations

```python
from config import MONGO_URI
import pymongo

client = pymongo.MongoClient(MONGO_URI)
db = client['YOUR_DB']['YOUR_COLLECTION']

# Test query
result = db.find_one({"nftID": 1})
print(result)
```

## Troubleshooting

### MongoDB Connection Error

```
Failed to connect to MongoDB
```

- Verify `MONGO_URI` in `.env` is correct
- Check MongoDB instance is running
- Ensure IP whitelist includes your machine (MongoDB Atlas)

### API Rate Limiting

```
HTTP 429 - Too Many Requests
```

- Increase `time.sleep()` between requests in `main.py`
- Default is 1.1 seconds - adjust as needed
- Consider upgrading API tier

### Missing NFTs in Distribution Database

Run validation:

```python
from parseNFT import cross_check_nfts_in_NFTDATABASE_and_OWNERDBS

cross_check_nfts_in_NFTDATABASE_and_OWNERDBS()
```

## Contributing

When contributing to this project:

1. Follow PEP 8 style guidelines
2. Add descriptive docstrings to functions
3. Update `.env.example` if adding new environment variables
4. Never commit actual `.env` files
5. Test database operations before deployment

## License

[Add your license here]

## Support

For issues or questions:
2. Review database logs in MongoDB
3. Check API documentation for integration issues
4. Review recent changes in `update.py` logs collection

## Changelog

### Version 1.0
- Initial release
- Core NFT synchronization functionality
- Trait-based staking rate calculation
- Owner distribution management
- OpenSea listing integration
- Raffle system
- Local backup supports
