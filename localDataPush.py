import json
from operator import itemgetter
from config import LOCAL_OWNERDBS_BACKUP, LOCAL_BACKUP_PATH

output = []

f = open(LOCAL_OWNERDBS_BACKUP, "r")
data = json.load(f)

for ownerRecord in data:
    print("WALLET ADDRESS: ", ownerRecord["owner"], "COUNT: ", len(ownerRecord["nft_ids"]))
    
    ownerDict = {
        "owner": ownerRecord["owner"],
        "total": len(ownerRecord["nft_ids"]),
        "stakingRate": 0
    }

    output.append(ownerDict)

f = open(LOCAL_BACKUP_PATH + 'nftdata.json', "r")
data = json.load(f)
nftList = []

for nftRecord in data:
    nftList.append(nftRecord)

sortedList = sorted(nftList, key=itemgetter('nftID'))

for nftData in nftList:
    address = nftData["owner"]
    rate = nftData["tokenRate"]

    for ownerInfo in output:
        if ownerInfo["owner"] == address:
            ownerInfo["stakingRate"] = ownerInfo["stakingRate"] + rate

for ownerInfo in output:
    ownerInfo["stakingRate"] = round(ownerInfo["stakingRate"], 3)
    print("WALLET ADDRESS: ", ownerInfo["owner"], "RATE: ", ownerInfo["stakingRate"])

