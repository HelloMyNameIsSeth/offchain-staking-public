from importlib.metadata import distribution
from operator import itemgetter
import requests
import json
import copy
import pymongo
import time
from tabulate import tabulate
from config import (
    COLLECTION_TOTAL_SUPPLY, MONGO_URI, MONGO_HOST, MONGO_PORT, MORALIS_NFT_CONTRACT, MORALIS_API_KEY,
    DB_NAME, NFTDATA_COLLECTION, OWNERDBS_COLLECTION, TESTDATA_COLLECTION, TESTCOLLECTION_COLLECTION,
    RAFFLEORDERS_COLLECTION, RAFFLES_COLLECTION
)

client = pymongo.MongoClient(MONGO_URI)
db = client[DB_NAME][NFTDATA_COLLECTION]
distroDB = client[DB_NAME][OWNERDBS_COLLECTION]

raffleOrdersDB = client[DB_NAME][RAFFLEORDERS_COLLECTION]
raffleDB = client[DB_NAME][RAFFLES_COLLECTION]

testdb = client[DB_NAME][TESTDATA_COLLECTION]
testDistroDB = client[DB_NAME][TESTCOLLECTION_COLLECTION]

listOfOwners = []


def getDatabaseOwnersFromDatabase(supply):
    """Retrieves NFT data from MongoDB, returning list of dicts with nftID, owner, rate, and traits."""
    databaseOwners = []
    print("GETTING DATABASE OWNERS")
    for nftIndex in range(0, supply):
        query = { "nftID": nftIndex }
        nftData = db.find(query)

        for nftRecord in nftData:
            nftDict = {
                "nftID": nftRecord["nftID"],
                "owner": nftRecord["owner"],
                "rate":nftRecord["tokenRate"],
                "traits":nftRecord["traits"]
            }
            databaseOwners.append(nftDict)
            print("databaseID: ", nftRecord["nftID"])
    
    return databaseOwners

def getDatabaseOwnersFromLocal():
    """Loads NFT data from local JSON file."""
    databaseOwners = []
    from config import LOCAL_NFTDATA_BACKUP
    f = open(LOCAL_NFTDATA_BACKUP, "r")
    data = json.load(f)

    print("GETTING DATABASE OWNERS")

    for nftRecord in data:
        nftDict = {
            "nftID": nftRecord["nftID"],
            "owner": nftRecord["owner"],
            "rate":nftRecord["tokenRate"],
            "traits":nftRecord["traits"]
        }
        databaseOwners.append(nftDict)
    
    return databaseOwners

def getDistroOwners(supply):
    """Retrieves unique owner information from distribution database."""
    databaseOwners = []
    ownerList = []
    counter = 0
    for nftIndex in range(0, supply):
        
        query = { "nft_ids": nftIndex }
        ownerData = distroDB.find(query)
        
        for ownerRecord in ownerData:
            if ownerRecord["owner"] not in ownerList:
                ownerDict = {
                    "owner": ownerRecord["owner"],
                    "stakingRate":ownerRecord["stakingRate"],
                    "totalCoinsOwned": ownerRecord["totalCoinsOwned"],
                }
                ownerList.append(ownerRecord["owner"])
                databaseOwners.append(ownerDict)
                counter = counter + 1
            else:
                counter = counter + 1
                continue
        print("databaseID: ", counter)
    
    return databaseOwners

def testNFTDatabaseOwners(sortedList, databaseOwners):
    """Compares NFT owners between API and database for validation."""
    counter = 0
    updatedOwners = []
    databaseNFT = []

    for nft in databaseOwners:
    
        index = sortedList[counter]
        counter = counter + 1

        broken_still_list = []

        print(index, "---", nft["nftID"])
        if index['nftID'] != nft['nftID']:
            nft_index = next((idex for (idex, d) in enumerate(sortedList) if d["nftID"] == counter), index["nftID"])
            sl = sortedList[nft_index]
            print("----INCORRECT ID-----")
            print("SL ID: ", sl["nftID"], "DB ID: ", nft["nftID"])
            print("SL OWNER: ", sl["owner"], "DB OWNER: ", nft["owner"])
            if counter != sl["nftID"]:
                broken_still_list.append(sl["nftID"])
                continue

            if nft["owner"] != sl["owner"]:
                print()
                updatedOwners.append(sl)
                databaseNFT.append(nft)

            print("INCORRECT NFT ID - FIXING --","counter: ",counter," -- nftID:", sl["nftID"])
            

        else:
            print("---CORRECT ID------")
            if nft["owner"] != index["owner"]:
                updatedOwners.append(index)
                databaseNFT.append(nft)
            print("INDEX ID: ", index["nftID"], "DB ID: ", nft["nftID"])
            print("INDEX OWNER: ", index["owner"], "DB OWNER: ", nft["owner"])
        
        print("---------------------")
        

    for z in updatedOwners:
        print(z)

    for t in broken_still_list:
        print(t)
    

def updateNFTDatabaseOwners(sortedList, databaseOwners):
    counter = 0
    updatedOwners = []
    databaseNFT = []

    """
    Checks to see if the owners are the same between database and API call.
    Compares each NFT's owner from the database with the API response.
    """
    for nft in databaseOwners:
    
        index = sortedList[counter]
        counter = counter + 1

        broken_still_list = []

        """
        Check to ensure NFT ID in database matches counter.
        Both lists are sorted, so if they don't match, find the right index.
        """
        
        if index['nftID'] != nft['nftID']:
            nft_index = next((idex for (idex, d) in enumerate(sortedList) if d["nftID"] == counter), index["nftID"])
            sl = sortedList[nft_index]

            # Ignore rare double-up occurrences
            if counter != sl["nftID"]:
                broken_still_list.append(sl["nftID"])
                continue

            if nft["owner"] != sl["owner"]:
                updatedOwners.append(sl)
                databaseNFT.append(nft)

        else:
            if nft["owner"] != index["owner"]:
                updatedOwners.append(index)
                databaseNFT.append(nft)
        
    """
    Order of operations:
    1. Check NFT database and pulled owners from API
    2. If differences in owners, update NFT database
    3. Check distribution database to see if owners are the same (shouldn't be)
    4. Update distribution database NFTs owned, staking rate, and NFT IDs
    """
    for x in updatedOwners:
        print("UPDATING:", x)

        """
        Updating NFT data in database.
        Getting data for the NFT in nftdatabase and distribution.
        """
        nftID = x["nftID"]
        newOwner = x["owner"]
        nftIDfilter = {"nftID":nftID}
        newValues = { "$set" : {'owner' : newOwner}}
        db.update_one(nftIDfilter, newValues)
        print("---------")
        print("updated NFT database owner")
        print("---------")

        distroIDfilter = { "nft_ids": nftID }
        oldOwner = distroDB.find(distroIDfilter)
        nftdata =  db.find(nftIDfilter)

        oldOwnerAddress = ""
        oldOwnerStakingRate = 0
        oldOwnerNFTs = 0
        

        for t in oldOwner:
            oldOwnerAddress = t["owner"]
            oldOwnerStakingRate = t["stakingRate"]
            oldOwnerNFTs = t["nftsOwned"]

            print("Old Owner Address:", oldOwnerAddress)
            print("Old Owner SR:", oldOwnerStakingRate)
            print("Old Owner NFTs:", oldOwnerNFTs)
            print("---------")

        print("New Owner of NFT:", newOwner, "Old Owner of NFT:", oldOwnerAddress)
        "---------"
        
        # Get staking rate of current ERC721 token
        tokenRate = 0
        for j in nftdata:
            tokenRate = j["tokenRate"]

        # Adjust old owner: remove NFT ID and update staking rate
        distroDB.update_one({"owner":oldOwnerAddress}, {"$pull": {"nft_ids":nftID}})
        print("Removed", nftID, "from", oldOwnerAddress)
        
        
        # If owner only owned 1 NFT, set both rate and owned count to 0
        if oldOwnerNFTs == 1:
            distroDB.update_one({"owner":oldOwnerAddress}, {"$set": {"nftsOwned":0}})
            distroDB.update_one({"owner":oldOwnerAddress}, {"$set": {"stakingRate":0}})
            print(oldOwnerAddress, "No remaining NFTs")
            print("---------")
        else:
            # Update staking rate and NFTs owned for the old owner
            newStakingRate = round(oldOwnerStakingRate - tokenRate,3)
            newNFTamount = oldOwnerNFTs - 1

            distroDB.update_one({"owner":oldOwnerAddress}, {"$set": {"nftsOwned":newNFTamount}})
            distroDB.update_one({"owner":oldOwnerAddress}, {"$set": {"stakingRate":newStakingRate}})
            print("old NFT amount:",oldOwnerNFTs)
            print("updated NFT amount:", newNFTamount)
            print("old staking rate:",oldOwnerStakingRate)
            print("new staking rate:", newStakingRate)
            print("--------------")
            
        
        count = distroDB.count_documents({ "owner": newOwner })

        if count == 0:
            dict = {"owner" : newOwner,
            "nftsOwned": 1,
            "nft_ids" : [nftID],
            "stakingRate": round(tokenRate, 3),
            "totalCoinsOwned":round(tokenRate, 3),
            }
            distroDB.insert_one(dict)
            print(newOwner,"is a new user, adding to distrodatabase")
        
        else:
            print("updating user in distro database", newOwner)
            newNFTamount = 0
            newStakingRate = 0

            ownerQuery = { "owner": newOwner }
            findNewOwner = distroDB.find(ownerQuery)

            for i in findNewOwner:
                newNFTamount = i["nftsOwned"] + 1
                newStakingRate = round(i["stakingRate"] + tokenRate, 3)

            distroDB.update_one({"owner":newOwner}, {"$set": {"nftsOwned":newNFTamount}})
            distroDB.update_one({"owner":newOwner}, {"$set": {"stakingRate":newStakingRate}})
            
            distroDB.update_one({"owner":newOwner}, {"$push": {"nft_ids":nftID}})

            print(newOwner,"updated NFT amount:", newNFTamount, "staking rate:", newStakingRate)

            print("old NFT amount:",i["nftsOwned"])
            print("updated NFT amount:", newNFTamount)
            print("old staking rate:",i["stakingRate"])
            print("new staking rate:", newStakingRate)
            print("--------------")
            

        print(x["nftID"], " updated")
        print("------------------------------------------------------")


def refresh_distroDBOwners():
    counter = 0
    print("---------------------")
    print("-----------STARTING")
    print("---------------------")
    while counter <= COLLECTION_TOTAL_SUPPLY:
        counter += 1
        print("counter: ", counter)
        dbquery = { "nftID": counter }
        nftdata =  db.find(dbquery)
        dbOwner = ""
        
        for x in nftdata:
            dbOwner = x["owner"]

        distroquery = { "nft_ids": counter }
        distroData = distroDB.find(distroquery)
        distroOwner = ""

        for z in distroData:
            distroOwner = z["owner"]
        
        if dbOwner == distroOwner:
            continue
        else:
            distroDB.update_one({"owner":distroOwner}, {"$pull": {"nft_ids":counter}})
            distroDB.update_one({"owner":dbOwner}, {"$push": {"nft_ids":counter}})
            print("updated owner: ", dbOwner)


def update_distroDBOwners():
    counter = 0
    print("---------------------")
    print("-----------STARTING")
    print("---------------------")
    while counter <= COLLECTION_TOTAL_SUPPLY:
        counter += 1
        print("counter: ", counter)
        dbquery = { "nftID": counter }
        nftdata =  db.find(dbquery)
        dbOwner = ""
        
        for x in nftdata:
            dbOwner = x["owner"]

        distroquery = { "nft_ids": counter }
        distroData = distroDB.find(distroquery)
        distroOwner = ""

        for z in distroData:
            distroOwner = z["owner"]
        
        if dbOwner == distroOwner:
            continue
        else:
            distroDB.update_one({"owner":distroOwner}, {"$pull": {"nft_ids":counter}})
            distroDB.update_one({"owner":dbOwner}, {"$push": {"nft_ids":counter}})
            print("updated owner: ", dbOwner)

# DEPRECATED: Used to update NFTs on local device
def localUpdate():
    output = []
    from config import LOCAL_OWNERDBS_BACKUP
    f = open(LOCAL_OWNERDBS_BACKUP, "r")
    data = json.load(f)

    for i in data:
        print("WALLET ADDRESS: ", i["owner"],"COUNT: ", len(i["nft_ids"]))
        
        dict = {
            "owner":i["owner"],
            "total":len(i["nft_ids"]),
            "stakingRate":0
        }

        output.append(dict)

    from config import LOCAL_BACKUP_PATH
    f = open(LOCAL_BACKUP_PATH + 'nftdata.json', "r")
    data = json.load(f)
    tlist = []

    for x in data:
        tlist.append(x)

    sortedList = sorted(tlist, key=itemgetter('nftID'))

    for z in sortedList:
        address = z["owner"]
        rate = z["tokenRate"]

        for y in output:
            if y["owner"] == address:
                y["stakingRate"] = y["stakingRate"] + rate

    for c in output:
        c["stakingRate"] = round(c["stakingRate"], 3)
        print("WALLET ADDRESS: ", c["owner"],"RATE: ", c["stakingRate"])
        distroDB.update_one({"owner": c["owner"]}, {"$set": {"stakingRate":c["stakingRate"]}})
        distroDB.update_one({"owner": c["owner"]}, {"$set": {"nftsOwned":c["total"]}})
      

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
        dict = {
            "nftID": int(x["token_id"]),
            "owner": x["owner_of"]
            }

        listOfOwners.append(dict)
    print("success")

    cursor = data['cursor']
    return cursor

def updateCoins(listOfOwners):

    docCount = db.count_documents({})
    docCount = docCount + 1

    unique = list(set(listOfOwners))
    
    for x in unique:

        myquery = { "owner": x }
        mydoc = db.find(myquery)
        
        for k in mydoc:
            filter = { "owner": x }
            newValues = { "$set" : {'totalCoinsOwned' : k["totalCoinsOwned"] + k["stakingRate"]}}
            db.update_one(filter, newValues)
            print("confirmed update: ", x)


def update():
    newvalues = { "$unset": { "nftsOwned": 0 }}
    distroDB.update_many({},{"$unset": {"count":""}})

def addToken():
    distroDB.update_many({ }, [{"$set": {"token": ""}}])

def addAddress(address):
    addressLength = len(address)
    if addressLength != 42:
        return {"success": False, "message": "Check to make sure that you're adding a proper ETH wallet address"}
    
    lowerAddress = address.lower()
    count = testDistroDB.count_documents({"owner": lowerAddress})
    
    if count == 0:
        testDistroDB.insert_one({
            "owner": lowerAddress,
            "nftsOwned": 0,
            "nft_ids": [],
            "stakingRate": 0,
            "totalCoinsOwned": 0,
        })
        return {"success": True, "message": "Address Added"}
    else:
        return {"success": False, "message": "Error adding address, may already exist in database"}

