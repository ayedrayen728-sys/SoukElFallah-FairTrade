
from strawberry.django.views import AsyncGraphQLView
from .loaders import create_lots_loader


class SoukGraphQLView(AsyncGraphQLView):

    async def get_context(self, request, response):
        return {
            "request": request,
            "lots_by_coop_loader": create_lots_loader()
        }
