import { api } from "./client";
import type {
  InventoryItem,
  InventoryItemCreatePayload,
  ListQueryParams,
  PaginatedResponse,
  PurchaseOrder,
  PurchaseOrderCreatePayload,
  PurchaseOrderItem,
  PurchaseOrderItemInput,
  ReceiveGoodsPayload,
  StockTransaction,
  StockTransactionCreatePayload,
  Supplier,
  SupplierCreatePayload,
} from "../types";

export const inventoryApi = {
  // Suppliers
  listSuppliers: async (params?: ListQueryParams): Promise<PaginatedResponse<Supplier>> => {
    const res = await api.get<PaginatedResponse<Supplier>>("/inventory/suppliers/", { params });
    return res.data;
  },
  getSupplier: async (id: string): Promise<Supplier> => {
    const res = await api.get<Supplier>(`/inventory/suppliers/${id}/`);
    return res.data;
  },
  createSupplier: async (payload: SupplierCreatePayload): Promise<Supplier> => {
    const res = await api.post<Supplier>("/inventory/suppliers/", payload);
    return res.data;
  },
  updateSupplier: async (
    id: string,
    payload: Partial<SupplierCreatePayload>
  ): Promise<Supplier> => {
    const res = await api.patch<Supplier>(`/inventory/suppliers/${id}/`, payload);
    return res.data;
  },
  deleteSupplier: async (id: string): Promise<void> => {
    await api.delete(`/inventory/suppliers/${id}/`);
  },

  // Inventory Items
  listItems: async (params?: ListQueryParams): Promise<PaginatedResponse<InventoryItem>> => {
    const res = await api.get<PaginatedResponse<InventoryItem>>("/inventory/items/", { params });
    return res.data;
  },
  getItem: async (id: string): Promise<InventoryItem> => {
    const res = await api.get<InventoryItem>(`/inventory/items/${id}/`);
    return res.data;
  },
  createItem: async (payload: InventoryItemCreatePayload): Promise<InventoryItem> => {
    const res = await api.post<InventoryItem>("/inventory/items/", payload);
    return res.data;
  },
  updateItem: async (
    id: string,
    payload: Partial<InventoryItemCreatePayload>
  ): Promise<InventoryItem> => {
    const res = await api.patch<InventoryItem>(`/inventory/items/${id}/`, payload);
    return res.data;
  },
  deleteItem: async (id: string): Promise<void> => {
    await api.delete(`/inventory/items/${id}/`);
  },
  getLowStockItems: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<InventoryItem> | InventoryItem[]> => {
    const res = await api.get<PaginatedResponse<InventoryItem> | InventoryItem[]>(
      "/inventory/items/low_stock/",
      { params }
    );
    return res.data;
  },

  // Purchase Orders
  listPurchaseOrders: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<PurchaseOrder>> => {
    const res = await api.get<PaginatedResponse<PurchaseOrder>>("/inventory/purchase-orders/", {
      params,
    });
    return res.data;
  },
  getPurchaseOrder: async (id: string): Promise<PurchaseOrder> => {
    const res = await api.get<PurchaseOrder>(`/inventory/purchase-orders/${id}/`);
    return res.data;
  },
  createPurchaseOrder: async (payload: PurchaseOrderCreatePayload): Promise<PurchaseOrder> => {
    const res = await api.post<PurchaseOrder>("/inventory/purchase-orders/", payload);
    return res.data;
  },
  updatePurchaseOrder: async (
    id: string,
    payload: Partial<PurchaseOrderCreatePayload>
  ): Promise<PurchaseOrder> => {
    const res = await api.patch<PurchaseOrder>(`/inventory/purchase-orders/${id}/`, payload);
    return res.data;
  },
  deletePurchaseOrder: async (id: string): Promise<void> => {
    await api.delete(`/inventory/purchase-orders/${id}/`);
  },
  submitPurchaseOrder: async (id: string): Promise<PurchaseOrder> => {
    const res = await api.post<PurchaseOrder>(`/inventory/purchase-orders/${id}/submit/`);
    return res.data;
  },
  approvePurchaseOrder: async (id: string): Promise<PurchaseOrder> => {
    const res = await api.post<PurchaseOrder>(`/inventory/purchase-orders/${id}/approve/`);
    return res.data;
  },
  receiveGoods: async (id: string, payload?: ReceiveGoodsPayload): Promise<PurchaseOrder> => {
    const res = await api.post<PurchaseOrder>(
      `/inventory/purchase-orders/${id}/receive_goods/`,
      payload ?? {}
    );
    return res.data;
  },

  // Purchase Order Line Items
  listPurchaseOrderItems: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<PurchaseOrderItem>> => {
    const res = await api.get<PaginatedResponse<PurchaseOrderItem>>(
      "/inventory/purchase-order-items/",
      { params }
    );
    return res.data;
  },
  createPurchaseOrderItem: async (
    payload: PurchaseOrderItemInput & { purchase_order: string }
  ): Promise<PurchaseOrderItem> => {
    const res = await api.post<PurchaseOrderItem>("/inventory/purchase-order-items/", payload);
    return res.data;
  },

  // Stock Transactions
  listTransactions: async (
    params?: ListQueryParams
  ): Promise<PaginatedResponse<StockTransaction>> => {
    const res = await api.get<PaginatedResponse<StockTransaction>>("/inventory/transactions/", {
      params,
    });
    return res.data;
  },
  createTransaction: async (payload: StockTransactionCreatePayload): Promise<StockTransaction> => {
    const res = await api.post<StockTransaction>("/inventory/transactions/", payload);
    return res.data;
  },
};
