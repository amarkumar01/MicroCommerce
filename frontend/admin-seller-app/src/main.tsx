import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import {
  AppBar,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Container,
  CssBaseline,
  Grid2,
  Stack,
  TextField,
  Toolbar,
  Typography
} from "@mui/material";
import DashboardIcon from "@mui/icons-material/Dashboard";
import StorefrontIcon from "@mui/icons-material/Storefront";
import Inventory2Icon from "@mui/icons-material/Inventory2";
import FactCheckIcon from "@mui/icons-material/FactCheck";
import AnalyticsIcon from "@mui/icons-material/Analytics";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import axios from "axios";
import "./styles.css";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";
const api = axios.create({ baseURL: API_BASE_URL });
const queryClient = new QueryClient();

function Shell() {
  const pages = [
    ["/", "Dashboard"],
    ["/seller-registration", "Seller registration"],
    ["/store", "Store profile"],
    ["/products", "Products"],
    ["/inventory", "Inventory"],
    ["/orders", "Orders"],
    ["/shipments", "Shipments"],
    ["/users", "Users"],
    ["/seller-approval", "Seller approval"],
    ["/categories", "Categories"],
    ["/reviews", "Reviews"],
    ["/analytics", "Analytics"]
  ];
  return (
    <>
      <CssBaseline />
      <AppBar position="sticky" color="inherit" elevation={1}>
        <Toolbar className="toolbar">
          <Typography variant="h6">MicroCommerce Console</Typography>
          <Stack direction="row" spacing={1} className="nav">
            {pages.map(([to, label]) => <Button key={to} component={Link} to={to} size="small">{label}</Button>)}
          </Stack>
        </Toolbar>
      </AppBar>
      <Container maxWidth="xl" className="page">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/seller-registration" element={<SellerRegistration />} />
          <Route path="/store" element={<Panel title="Store profile" items={["Store name", "Description", "Verification status", "Seller rating"]} />} />
          <Route path="/products" element={<Products />} />
          <Route path="/inventory" element={<Panel title="Inventory management" items={["Available stock", "Reserved stock", "Low-stock alerts", "Transaction history"]} />} />
          <Route path="/orders" element={<Panel title="Order management" items={["Awaiting payment", "Paid", "Processing", "Cancellation rules"]} />} />
          <Route path="/shipments" element={<Panel title="Shipment updates" items={["Dispatch", "In transit", "Out for delivery", "Delivered", "Returned"]} />} />
          <Route path="/users" element={<Panel title="User management" items={["Disable accounts", "View profile", "Audit sensitive changes"]} />} />
          <Route path="/seller-approval" element={<SellerApproval />} />
          <Route path="/categories" element={<Panel title="Category management" items={["Parent categories", "Child categories", "Activation", "Tree view"]} />} />
          <Route path="/reviews" element={<Panel title="Review moderation" items={["Published", "Hidden", "Rating", "Text review"]} />} />
          <Route path="/analytics" element={<Analytics />} />
        </Routes>
      </Container>
    </>
  );
}

function Dashboard() {
  return (
    <Grid2 container spacing={2}>
      {[
        [<DashboardIcon />, "Operations", "Orders, payments and shipping state"],
        [<StorefrontIcon />, "Sellers", "Seller approval and store health"],
        [<Inventory2Icon />, "Catalogue", "Products, categories and inventory"],
        [<FactCheckIcon />, "Moderation", "Users, products and reviews"],
        [<AnalyticsIcon />, "Analytics", "Revenue and best sellers"]
      ].map(([icon, title, body]) => (
        <Grid2 key={String(title)} size={{ xs: 12, md: 4 }}>
          <Card className="panel"><CardContent><Stack direction="row" spacing={1} alignItems="center">{icon}<Typography variant="h6">{title}</Typography></Stack><Typography color="text.secondary">{body}</Typography></CardContent></Card>
        </Grid2>
      ))}
    </Grid2>
  );
}

function SellerRegistration() {
  return (
    <Panel title="Seller registration" items={["Seller user", "Store name", "Pending verification", "Approval workflow"]}>
      <Grid2 container spacing={2} marginTop={1}>
        <Grid2 size={{ xs: 12, md: 6 }}><TextField fullWidth label="Store name" /></Grid2>
        <Grid2 size={{ xs: 12, md: 6 }}><TextField fullWidth label="Business contact" /></Grid2>
      </Grid2>
    </Panel>
  );
}

function Products() {
  const { data = [] } = useQuery({ queryKey: ["console-products"], queryFn: async () => (await api.get("/api/v1/products")).data.data.items });
  return (
    <Panel title="Product management" items={["Create", "Edit", "Deactivate", "Seller ownership"]}>
      <Grid2 container spacing={2} marginTop={2}>
        {data.slice(0, 8).map((product: any) => (
          <Grid2 key={product.id} size={{ xs: 12, md: 3 }}>
            <Card variant="outlined"><CardContent><Typography variant="h6">{product.name}</Typography><Typography>${product.price}</Typography></CardContent></Card>
          </Grid2>
        ))}
      </Grid2>
    </Panel>
  );
}

function SellerApproval() {
  const { data = [] } = useQuery({ queryKey: ["sellers"], queryFn: async () => (await api.get("/api/v1/sellers")).data.data });
  return (
    <Panel title="Seller approval" items={["Pending", "Approved", "Rejected", "Audit log"]}>
      <Stack spacing={1} marginTop={2}>
        {data.map((seller: any) => <Chip key={seller.id} label={`${seller.store_name}: ${seller.status}`} />)}
      </Stack>
    </Panel>
  );
}

function Analytics() {
  const { data } = useQuery({ queryKey: ["analytics"], queryFn: async () => (await api.get("/api/v1/analytics/summary")).data.data });
  return (
    <Panel title="Platform analytics" items={["Registrations", "Completed orders", "Revenue", "Best products", "Best sellers"]}>
      <pre className="json">{JSON.stringify(data ?? {}, null, 2)}</pre>
    </Panel>
  );
}

function Panel({ title, items, children }: { title: string; items: string[]; children?: React.ReactNode }) {
  return (
    <Card className="panel">
      <CardContent>
        <Typography variant="h5">{title}</Typography>
        <Stack direction="row" spacing={1} flexWrap="wrap" marginTop={2}>
          {items.map((item) => <Chip key={item} label={item} />)}
        </Stack>
        {children}
      </CardContent>
    </Card>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Shell />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>
);
