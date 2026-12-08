from fastapi import Header, HTTPException

async def verify_mtls_admin(
    x_client_verify: str = Header(...),
    x_client_fingerprint: str = Header(...)
):
    if x_client_verify != "SUCCESS":
        raise HTTPException(status_code=403, detail="Invalid certificate")
    # Здесь можно добавить проверку fingerprint в БД admins
    return {"fingerprint": x_client_fingerprint}
