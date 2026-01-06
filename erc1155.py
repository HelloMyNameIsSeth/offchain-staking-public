from moralis import evm_api
from config import MORALIS_API_KEY

api_key = MORALIS_API_KEY

def getOwners(address, tokenId):
    """Retrieves owners of a specific ERC1155 token ID from Moralis API."""
    params = {
        "chain": "eth",
        "format": "decimal",
        "address": address,
        "token_id": tokenId
    }

    result = evm_api.nft.get_nft_token_id_owners(
        api_key=api_key,
        params=params,
    )

    ownersList = []
    response = result["result"]
    
    for ownerRecord in response:
        ownerAddress = ownerRecord["owner_of"].lower()
        ownersList.append(ownerAddress)

    return ownersList