from ubb.modules import alive, bin, cardgen, chk, proxytest, scrape


def register_all(client, ctx) -> None:
    alive.register(client, ctx)
    chk.register(client, ctx)
    bin.register(client, ctx)
    cardgen.register(client, ctx)
    scrape.register(client, ctx)
    proxytest.register(client, ctx)