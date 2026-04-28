import { create } from "zustand";
import { CartItem, Product } from "../types";

interface CartState {
  items: CartItem[];
  add: (product: Product, qty?: number) => void;
  remove: (productId: number) => void;
  updateQty: (productId: number, qty: number) => void;
  clear: () => void;
  total: () => number;
}

export const useCartStore = create<CartState>((set, get) => ({
  items: [],
  add: (product, qty = 1) => {
    set((s) => {
      const existing = s.items.find((i) => i.product.id === product.id);
      if (existing) {
        return {
          items: s.items.map((i) =>
            i.product.id === product.id ? { ...i, quantity: i.quantity + qty } : i
          ),
        };
      }
      return { items: [...s.items, { product, quantity: qty }] };
    });
  },
  remove: (productId) => set((s) => ({ items: s.items.filter((i) => i.product.id !== productId) })),
  updateQty: (productId, qty) =>
    set((s) => ({
      items: qty <= 0
        ? s.items.filter((i) => i.product.id !== productId)
        : s.items.map((i) => (i.product.id === productId ? { ...i, quantity: qty } : i)),
    })),
  clear: () => set({ items: [] }),
  total: () => get().items.reduce((sum, i) => sum + Number(i.product.price) * i.quantity, 0),
}));
