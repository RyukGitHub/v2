import httpx

_TIMEOUT = httpx.Timeout(20.0, connect=10.0)


async def get(url: str):
    async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
        return await client.get(url)


async def post(url: str, pdata, headers: dict | None = None, cookies: dict | None = None):
    async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as client:
        return await client.post(url, data=pdata, headers=headers, cookies=cookies)