import requests
import json
import copy
import pymongo
import time
import pandas as pd
import bson.json_util as json_util

from tabulate import tabulate
from operator import indexOf, itemgetter
from erc1155 import getOwners
from config import (
    MONGO_URI, MONGO_HOST, MONGO_PORT, MORALIS_NFT_CONTRACT, MORALIS_API_KEY,
    LOCAL_NFT_DATA_PATH, COLLECTION_TOTAL_SUPPLY, DB_NAME, NFTDATA_COLLECTION,
    OWNERDBS_COLLECTION, TESTDATA_COLLECTION, TESTCOLLECTION_COLLECTION
)

client = pymongo.MongoClient(MONGO_URI)

db = client[DB_NAME][NFTDATA_COLLECTION]
distroDB = client[DB_NAME][OWNERDBS_COLLECTION]
testdb = client[DB_NAME][TESTDATA_COLLECTION]
testDistroDB = client[DB_NAME][TESTCOLLECTION_COLLECTION]

listOfOwners = []

def get_nft_owners(offset, cursor):
    """Fetches NFT owners from Moralis API with pagination support."""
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
        dict = {
            "nftID": int(x["token_id"]),
            "owner": x["owner_of"]
        }

        listOfOwners.append(dict)
    print("success")

    cursor = data['cursor']
    return cursor

def addToDatabase():
    """Reads NFT JSON files, assigns trait rates, and inserts into database."""
    fileCounter = 1
    supply = COLLECTION_TOTAL_SUPPLY

    while fileCounter <= supply:
        f = open(f'{LOCAL_NFT_DATA_PATH}{fileCounter}.json', "r")
        data = json.load(f)

        edition = data["edition"]
        attributes = data["attributes"]

        tokenrate = 0

        for attribute in attributes:
            match attribute["value"]:
                    case "Hat":
                        attribute.update({"rate":1})
                    case "Shirt": 
                        attribute.update({"rate":1})
                    case "Pants": 
                        attribute.update({"rate":1})

        for attr in attributes:
            tokenrate = tokenrate + attr["rate"]            

        db.insert_one({
            "nftID": int(edition),
            "traits": attributes,
            "owner": "noOwner",
            "tokenRate": round(tokenrate, 4),
            "listed": False,
        })
        print(edition)
        fileCounter = fileCounter + 1


def exportNFTData():
    """Exports NFT data from database to JSON file."""
    fileCounter = 1
    supply = COLLECTION_TOTAL_SUPPLY
    queryList = []

    while fileCounter <= supply:
        query = { "nftID": fileCounter }
        nftData = db.find(query)
        queryList.append(nftData[0])
        fileCounter = fileCounter + 1  

    with open("data.json", "w") as outfile:
        outfile.write(json_util.dumps(queryList))

def exportOwnerDBData():
    """Exports owner distribution database to JSON file."""
    queryList = []
    databaseOwners = []
    
    for nftId in range(0, COLLECTION_TOTAL_SUPPLY+1):
        query = { "nft_ids": nftId }
        ownerData = distroDB.find(query)

        for owner in ownerData:
            databaseOwners.append(owner["owner"])
        
        print("databaseID: ", nftId)
    
    unique = list(set(databaseOwners))

    for ownerId in unique:
        query = { "owner": ownerId }
        ownerData = db.find(query)
        queryList.append(ownerData[0])

    with open("OwnerData.json", "w") as outfile:
        outfile.write(json_util.dumps(queryList))

def queryDatabaseOwners():
    """Queries distribution database owners."""
    fileCounter = 1
    supply = 4211
    queryList = []

    while fileCounter <= supply:
        query = { "nftID": fileCounter }
        ownerData = distroDB.find(query)
        queryList.append(ownerData[0])
        fileCounter = fileCounter + 1
        
    with open("data.json", "w") as outfile:
        outfile.write(json_util.dumps(queryList))
def coinDistro():
    """Builds owner distribution data from NFT owners retrieved via API."""
    cursor = None
    for batchNum in range(0, 100):
        cursor = get_nft_owners(batchNum*100, cursor)
        time.sleep(1.1)
    
    sortedList = sorted(listOfOwners, key=itemgetter('nftID'))

    ownerList = []
    ownerdictList = []
    
    for nft in sortedList:
        stakingRate = 0
        query = { "nftID": nft["nftID"] }
        nftData = db.find(query)
        for nftRecord in nftData:
            stakingRate = nftRecord["tokenRate"]

        if nft["owner"] in ownerList:
            index = ownerList.index(nft["owner"])
            ownerRecord = ownerdictList[index]

            ownerRecord["nftsOwned"] = ownerRecord["nftsOwned"] + 1
            ownerRecord["stakingRate"] = ownerRecord["stakingRate"] + stakingRate
            ownerRecord["nft_ids"].append(nft["nftID"])
            print("Updated ", nft["owner"])

        else:
            ownerDict = {
                "owner": nft["owner"],
                "nftsOwned": 1,
                "nft_ids": [nft["nftID"]],
                "stakingRate": stakingRate,
                "totalCoinsOwned": 0,
            }
            ownerdictList.append(ownerDict)
            ownerList.append(nft["owner"])
            print("Added ", nft["owner"])
    
    return ownerdictList
           
def distroDatabaseAdd():
    """Adds distribution list to database."""
    list = coinDistro()
    for x in list:
        distroDB.insert_one(x) 

def cross_check_nfts_in_NFTDATABASE_and_OWNERDBS():
    """Validates that all NFTs are represented in owner distribution database."""
    from config import LOCAL_BACKUP_PATH
    f = open(LOCAL_BACKUP_PATH + 'ownerdbs.json', "r")
    data = json.load(f)

    nftIdList = []

    for owner in data:
        nftIds = owner["nft_ids"]
        for nftId in nftIds:
            nftIdList.append(nftId)
    
    sortedList = sorted(nftIdList)
    counter = 0
    missingNftList = []
    for currentId in sortedList:
        counter = counter + 1
        if counter != currentId:
            missingNftList.append(counter)
            counter = currentId
    
    for missingId in missingNftList:
        print(missingId)

def insert_ownerdistro(owner, nftID):
    """Inserts a new owner into the distribution database."""
    newOwner = owner
    tokenRate = 0

    nftIdfilter = {"nftID": nftID}
    nftData = db.find(nftIdfilter)
    
    for nftRecord in nftData:
        tokenRate = nftRecord["tokenRate"]

    ownerDict = {
        "owner": newOwner,
        "nftsOwned": 1,
        "nft_ids": [nftID],
        "stakingRate": round(tokenRate, 3),
        "totalCoinsOwned": round(tokenRate, 3),
    }

    distroDB.insert_one(ownerDict)
    
    nftIDfilter = {"nftID":nftID}
    nftdata =  db.find(nftIDfilter)
    for x in nftdata:
        TSR = x["tokenRate"]
    
    distroIDfilter = { "owner": newOwner }
    owner = distroDB.find(distroIDfilter)

    nftsOwned = 0
    ownerStakingRate = 0

    for z in owner:
        nftsOwned = z["nftsOwned"]
        ownerStakingRate = z["stakingRate"]

    ownerStakingRate = round(ownerStakingRate, 3)
    ownerStakingRate = ownerStakingRate + TSR

    nftsOwned = nftsOwned + 1
    
    distroDB.update_one({"owner":newOwner}, {"$push": {"nft_ids":nftID}})
    distroDB.update_one({"owner":newOwner}, {"$set": {"nftsOwned":nftsOwned}})
    distroDB.update_one({"owner":newOwner}, {"$set": {"stakingRate":ownerStakingRate}})

def calculateMedian():
    from config import LOCAL_OWNEDCOINS_BACKUP
    f = open(LOCAL_OWNEDCOINS_BACKUP, "r")   
    data = json.load(f)
    list = []

    total = 0
    for x in data:
        tco = x["totalCoinsOwned"]
        total = total + tco
        list.append(tco)

    total = total / len(list)
    print(f"median total coins owned are {total}")

def get_trait_amounts(traitName):
    """
    Retrieves a list of NFT IDs that have a specific trait.
    Queries the database for NFTs with the specified trait and collects their IDs.
    """
    filter = {"traits": {"$all": [{"$elemMatch":{'value': traitName}}]}}
    trait = db.find(filter)
    
    IDlist = []
    for x in trait:
        id = x["nftID"]
        IDlist.append(id)
        print(id)
    return IDlist

def boost_stake_rate(traitName, increase):
    """
    Boosts the stake rate of NFTs with a specific trait.
    Queries the database for NFTs with the specified trait,
    increases the tokenRate by the given amount, and saves to database.
    """
    filter = {"traits": {"$all": [{"$elemMatch":{'trait_type': traitName}}]}}
    trait = db.find(filter)
    
    for x in trait:
        id = x["nftID"]
        tokenRate = x["tokenRate"]
        boostedRate = tokenRate + increase
        print(boostedRate)
        print(id)
        db.update_one({"nftID":id}, {"$set": {"tokenRate":round(boostedRate,3)}})
        
def update_stakingRate_amounts(traitName, increase):
    """
    Increases the staking rate based on the trait and amount provided.
    Counts the number of NFTs of the trait type each address has
    and increases the rate per NFT owned.
    """
    filter = {"traits": { "$all": [
        {"$elemMatch":{'trait_type': traitName}}
    ]}}
    trait = db.find(filter)
    IDlist = []
    for x in trait:
        id = x["nftID"]
        IDlist.append(id)


    addressList = []
    for z in IDlist:
        print("ACCESSING:",z)
        addresses = distroDB.find({"nft_ids":z})
        for x in addresses:
            print(x)
            addressList.append(x["owner"])
    
    unique_list = list(set(addressList))
    
    counts = {string: addressList.count(string) for string in unique_list}


    for string, count in counts.items():
        
        total = increase * count
        distroDB.update_one({"owner":string}, 
                           { "$inc": { "stakingRate": round(total,3)}}) 
        
def get_trait_amounts(traitName):
    """Retrieves NFT IDs that have a specific trait."""
    filter = {"traits": {"$all": [{"$elemMatch": {'value': traitName}}]}}
    trait = db.find(filter)
    
    idList = []
    for nftData in trait:
        nftId = nftData["nftID"]
        idList.append(nftId)
        print(nftId)
    
    return idList

def boost_stake_rate(traitName, increase):
    """Increases token rate for NFTs with a specific trait."""
    filter = {"traits": {"$all": [{"$elemMatch": {'trait_type': traitName}}]}}
    trait = db.find(filter)
    
    for nftData in trait:
        nftId = nftData["nftID"]
        tokenRate = nftData["tokenRate"]
        boostedRate = tokenRate + increase
        print(boostedRate)
        print(nftId)
        db.update_one({"nftID": nftId}, {"$set": {"tokenRate": round(boostedRate, 3)}})

def update_stakingRate_amounts(traitName, increase):
    """Updates staking rates based on trait ownership counts."""
    filter = {"traits": {"$all": [{"$elemMatch": {'trait_type': traitName}}]}}
    trait = db.find(filter)
    
    idList = []
    for nftData in trait:
        nftId = nftData["nftID"]
        idList.append(nftId)

    addressList = []
    for nftId in idList:
        print("ACCESSING:", nftId)
        addresses = distroDB.find({"nft_ids": nftId})
        for ownerData in addresses:
            print(ownerData)
            addressList.append(ownerData["owner"])
    
    uniqueList = list(set(addressList))
    counts = {address: addressList.count(address) for address in uniqueList}

    for address, count in counts.items():
        total = increase * count
        distroDB.update_one({"owner": address}, 
                           {"$inc": {"stakingRate": round(total, 3)}}) 
        
        print(address, "increased staking rate by: ", total)

def add_erc1155_to_users(address, ercid, rate, id):
    """Adds ERC1155 NFT staking rates to users."""
    ownersList = getOwners(address, ercid)
    unique = list(set(ownersList))
    
    for ownerAddress in unique:
        distroDB.update_one({"owner": ownerAddress}, {"$inc": {"stakingRate": rate}})
        print(ownerAddress, " Completed")

def test_data():
    """Tests basic database query."""
    result = db.find_one({"nftID": 1})
    print(result["nftID"])