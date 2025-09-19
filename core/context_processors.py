def cart_context(request):
    cart = request.session.get('cart', {})
    cart_item_count = sum(cart.values())
    return {'cart_item_count': cart_item_count}