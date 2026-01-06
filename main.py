from operator import itemgetter
from owners import getDatabaseOwnersFromDatabase, getDatabaseOwnersFromLocal, updateNFTDatabaseOwners, testNFTDatabaseOwners
from update import updateCoins
from config import MONGO_URI, MONGO_HOST, MONGO_PORT, DB_NAME, NFTDATA_COLLECTION, OWNERDBS_COLLECTION

import json
import time
import requests
import pymongo
import pprint

client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME][NFTDATA_COLLECTION]
distroDB = client[DB_NAME][OWNERDBS_COLLECTION]

def get_nft_owners(offset, cursor):
    """
    Retrieves all current owners of NFTs using Moralis API.
    Handles pagination with offset and cursor parameters.
    """
    from config import MORALIS_NFT_CONTRACT, MORALIS_API_KEY
    print("offset", offset)
    listOfOwners = []
    url = f"https://deep-index.moralis.io/api/v2/nft/{MORALIS_NFT_CONTRACT}/owners?chain=eth&format=decimal"
def get_nft_owners(offset, cursor):
    from config import MORALIS_NFT_CONTRACT, MORALIS_API_KEY
    print("offset", offset)
    ownersList = []
    url = f"https://deep-index.moralis.io/api/v2/nft/{MORALIS_NFT_CONTRACT}/owners?chain=eth&format=decimal"
    if cursor:
      url = url + "&cursor=%s" % cursor

    print("api_url", url)
    headers = {
        "Accept": "application/json",
        "X-API-Key": MORALIS_API_KEY
    }

    response = requests.get(url, headers=headers)
    data = response.json()
    result = data["result"]

    print("HTTP headers:", response.headers)
    for nftData in result:
        nftDict = {
            "nftID": int(nftData["token_id"]),
            "owner": nftData["owner_of"]
            }
        ownersList.append(nftDict)
    
    print("success")
    cursor = data['cursor']
    return cursor, ownersList

    
def main():
    database = getDatabaseOwnersFromDatabase(COLLECTION_TOTAL_SUPPLY+1)

    sortedDatabase = sorted(database, key=itemgetter('nftID'))
    print("LENGTH OF SORTED DATABASE ENTRIEs", len(sortedDatabase))
    for nftRecord in sortedDatabase:
        print("sortedDB: ", nftRecord["nftID"])

    ownersList = []
    cursor = None
    for batchNum in range(0, 101):
        cursor, retrievedOwners = get_nft_owners(batchNum*100, cursor)
        ownersList = ownersList + retrievedOwners
        time.sleep(1.1)

    sortedOwnersList = sorted(ownersList, key=itemgetter('nftID'))

    print("SORTED LIST LENGTH: ", len(sortedOwnersList))

    updateNFTDatabaseOwners(sortedOwnersList, sortedDatabase)

    print("------------ UPDATED USERS ----------------")

    updateCoins(sortedOwnersList)

    print("------------ COINS ADDED ----------------")
    print("------------ UPDATE COMPLETED ----------------")

main()