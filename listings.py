import requests
import json
import pymongo
from config import MONGO_URI, OPENSEA_API_KEY, OPENSEA_PROJECT_SLUG, DB_NAME, NFTDATA_COLLECTION, OWNERDBS_COLLECTION

client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME][NFTDATA_COLLECTION]
distroDB = client[DB_NAME][OWNERDBS_COLLECTION]

def fetch_and_process_listings():
    """Fetches listings from OpenSea API with pagination."""
    url = f"https://api.opensea.io/api/v2/listings/collection/{OPENSEA_PROJECT_SLUG}/all"
    headers = {
        "accept": "application/json",
        "x-api-key": OPENSEA_API_KEY
    }
    listingsList = []
    nextPageUrl = url

    while nextPageUrl:
        response = requests.get(nextPageUrl, headers=headers)
        if response.status_code != 200:
            print(f"Error fetching page: {response.status_code}")
            break

        result = response.json()
        listings = result["listings"]

        for listing in listings:
            protocolData = listing["protocol_data"]
            parameters = protocolData["parameters"]

            address = parameters["offerer"]
            offer = parameters["offer"]
            offerData = offer[0]

            listingDict = {"address": address, "token": offerData['identifierOrCriteria']}
            listingsList.append(listingDict)

        try:
            nextPageUrl = url + "?next=" + result["next"]
        except KeyError:
            nextPageUrl = ""
            return listingsList

def totalListed():
    """Calculates total staking rate for each address with listed NFTs."""
    listingsList = fetch_and_process_listings()
    listedAddresses = []
    addressesProcessed = []
    listingIndex = 0

    for listing in listingsList:
        listedIndex = 0
        rate = 0
        token = listing['token']
        query = { "nftID": int(token) }
        nftData = db.find(query)
        
        for nftRecord in nftData:
            rate = nftRecord["tokenRate"]

        if listing["address"] in addressesProcessed:
            for listedAddress in listedAddresses:
                if listedAddress['address'] == listing['address']:
                    addressDict = listedAddresses[listedIndex]
                    currentRate = addressDict['rate']
                    addressDict['rate'] = round(currentRate + rate, 3)
                    listedIndex = 0
                else:
                    listedIndex = listedIndex + 1
        else:  
            addressDict = {'address': listing['address'], 'rate': rate}
            listedAddresses.append(addressDict)
            addressesProcessed.append(listing['address'])

    return listedAddresses

def filter_unique_dicts(listOfDicts):
    """Removes duplicate dictionaries from a list."""
    uniqueDicts = []
    seenTuples = set()
    
    for dictItem in listOfDicts:
        dictTuple = tuple(sorted(dictItem.items()))
        
        if dictTuple not in seenTuples:
            seenTuples.add(dictTuple)
            uniqueDicts.append(dictItem)
    
    return uniqueDicts
