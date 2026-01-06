from operator import itemgetter
import requests
import json
import copy
import pymongo
import time
from tabulate import tabulate
from config import (
    MONGO_URI, MONGO_HOST, MONGO_PORT, MORALIS_NFT_CONTRACT, MORALIS_API_KEY, RESERVOIR_API_KEY,
    DB_NAME, NFTDATA_COLLECTION, OWNERDBS_COLLECTION, TESTCOLLECTION_COLLECTION,
    RAFFLEORDERS_COLLECTION, RAFFLES_COLLECTION, LOGS_COLLECTION, PRODUCTS_COLLECTION
)
from listings import totalListed, filter_unique_dicts 

client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME][NFTDATA_COLLECTION]
distroDB = client[DB_NAME][OWNERDBS_COLLECTION]
testDistroDB = client[DB_NAME][TESTCOLLECTION_COLLECTION]

raffleOrdersDB = client[DB_NAME][RAFFLEORDERS_COLLECTION]
raffleDB = client[DB_NAME][RAFFLES_COLLECTION]

logsDB = client[DB_NAME][LOGS_COLLECTION]
productsDB = client[DB_NAME][PRODUCTS_COLLECTION]

listOfOwners = []

def get_nft_owners(offset, cursor):
    print("offset", offset)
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

    for x in result:
        listOfOwners.append(x["owner_of"])

    print("success")

    cursor = data['cursor']
    return cursor


def updateCoins(ownersList):
    """Updates totalCoinsOwned for each unique owner by adding their stakingRate."""
    ownerAddresses = []
    for ownerRecord in ownersList:
        ownerAddresses.append(ownerRecord["owner"])

    uniqueAddresses = list(set(ownerAddresses))

    for ownerAddress in uniqueAddresses:
        query = { "owner": ownerAddress }
        ownerData = distroDB.find(query)

        for owner in ownerData:
            filter = { "owner": ownerAddress }
            stakingRate = round(owner["stakingRate"] * 5, 3)
            newValues = { "$set" : {'totalCoinsOwned' : round(owner["totalCoinsOwned"] + stakingRate, 3)}}
            distroDB.update_one(filter, newValues)
            
            print("confirmed update: ", ownerAddress)

def checkListing(offset, cursor):
    """
    Checks listings from a specific collection on Reservoir.
    Takes offset and cursor parameters, constructs a URL for fetching listings,
    and handles pagination using a cursor for fetching the next set of results.
    """
    """Fetches collection activity from Reservoir API with pagination support."""
    print("offset", offset)
    url = f"https://api.reservoir.tools/collections/activity/v6?collection={MORALIS_NFT_CONTRACT}&includeMetadata=false&types=ask&types=ask_cancel&types=sale"
    if cursor:
        url = url + "&continuation=%s" % cursor

    print("api_url", url)
    headers = {
        "Accept": "application/json",
        "X-API-Key": RESERVOIR_API_KEY
    }

    response = requests.get(url, headers=headers)
    data = response.json()
    result = data["activities"]

    print(result)
    print("HTTP headers:", response.headers)
    print("success")

def removeDeletedRafflesFromOrders():
    """Removes orders for deleted raffles and updates their status to 'no win'."""
    rafflesOrders = raffleOrdersDB.find()
    raffles = raffleDB.find()

    finishedRaffles = []
    userOrders = []

    for raffle in raffles:
        if raffle["active"] == 0 or raffle["active"] == 1:
            finishedRaffles.append(raffle["_id"])

    for raffle in rafflesOrders:
    # Update the status of the matched raffle orders in the raffle orders database
        raffleOrdersDB.update_many(query, newvalues)

def removeOldRaffles():
    """
    Identifies and collects user orders associated with finished raffles.
    Retrieves all raffles and raffle orders from their respective databases,
    identifies finished raffles by checking their 'active' status,
    and collects IDs of raffle products for orders awaiting a draw
    that are not associated with finished raffles.
    """
    rafflesOrders = raffleOrdersDB.find()
    raffles = raffleDB.find()

    finishedRaffles = []
    userOrders = []

    for raffle in raffles:
        if raffle["active"] ==   0 or raffle["active"] ==   1:
            finishedRaffles.append(raffle["_id"])

    for raffle in rafflesOrders:
        if raffle["raffleID"] not in finishedRaffles and raffle["statusOf"] == "Awaiting Draw":
            userOrders.append(raffle["raffleProduct"]["_id"])


def removeRaffleTickets():
    filter = {"orderStatus":"processing"}
    raffleOrdersDB.delete_many(filter)
    

def addEntriesBackToRaffle(raffleID):
    raffles = raffleDB.find({"_id":raffleID})
    

    raffleOrders = raffleOrdersDB.find({"raffleID":raffleID})
    list = []

    total = 0
    # TODO: Refactor to use updateMany with a list for better performance
    for x in raffleOrders:
        numOfentries = x["numOfentries"]
        address = x["address"]
        list = [address] * numOfentries

        count = list.count(address)
        total = total + count
        print(address,": ", count)
        print(total)
        
    
def getLogs(lastElementsOfList):
    newlist = []
    logs = logsDB.find({})
    productID = 0

    

    for x in logs:
        newlist.append(x)
    
    export = newlist[-lastElementsOfList:]
    exportedProductIds = []
    for x in export:
        exportedProductIds.append(x["productId"])


    productsList = []
    for y in exportedProductIds:
        product = productsDB.find_one({"_id":int(y)})
        if product is None:
            print("we GET HERE")
            print(y)
            raffle = raffleDB.find_one({"_id":int(y)})  
            print(raffle)
            if raffle is None:
                productsList.append("Product Deleted, check ID manually")
            else:
                productsList.append(raffle["raffleName"])
        else:
            productsList.append(product["productName"])

    counter = 0
    amount = 0
    for x in export:
        x["productName"] = productsList[counter]
        amount = amount + x["amount"]
        counter = counter + 1

    for x in export:
        print(x)
    print("Total: ", amount, " YOUR COIN HERE")
    
def addYourCoin(increment, ListOfAddresses):
    """
    Increments the total coins owned by each address in the distribution database.
    Takes an increment amount and a list of addresses,
    then updates the totalCoinsOwned field for each address.
    """
    for x in ListOfAddresses:
        distroDB.update_one({"owner":x}, {"$inc": {"totalCoinsOwned": round(increment,  3)}})
        print(x, ": updated")

def refresh_nfts_owned():
    count = 0
    for doc in distroDB.find():
    # Calculate the size of the nft_ids array
        nft_ids_size = len(doc.get('nft_ids', []))
    
    # Update the nftsOwned field with the calculated size
        distroDB.update_one({'_id': doc['_id']}, {'$set': {'nftsOwned': nft_ids_size}})
        count = count + 1
        print(count)

def checkOwnersAreCorrect():
    # Iterate over each document in the nftdata collection
    for nftdata_doc in db.find():
        nftID = nftdata_doc['nftID']
        owner = nftdata_doc['owner']
        
        # Find the corresponding document in the ownerdbs collection
        ownerdbs_doc = distroDB.find_one({'owner': owner})
        
        # Check if the nftID exists in the nft_ids array of the found document
        if ownerdbs_doc and nftID in ownerdbs_doc['nft_ids']:
            continue
        else:
            print(f"nftID {nftID} does not belong to the correct owner or was not found in ownerdbs.")
