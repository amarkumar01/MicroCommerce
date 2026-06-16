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
import SearchIcon from "@mui/icons-material/Search";
import ShoppingCartIcon from "@mui/icons-material/ShoppingCart";
import LocalShippingIcon from "@mui/icons-material/LocalShipping";
import RateReviewIcon from "@mui/icons-material/RateReview";
import NotificationsIcon from "@mui/icons-material/Notifications";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import axios from "axios";
import "./styles.css";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";
const api = axios.create({ baseURL: API_BASE_URL });
const queryClient = new QueryClient();

function Shell() {
  return (
    <>
      <CssBaseline />
      <AppBar position="sticky" color="inherit" elevation={1}>
        <Toolbar className="toolbar">
          <Typography variant="h6">MicroCommerce</Typography>
          <Stack direction="row" spacing={1} className="nav">
            {["/", "/products", "/cart", "/orders", "/profile", "/notifications", "/recommendations"].map((to) => (
              <Button key={to} component={Link} to={to} size="small">
                {to === "/" ? "Home" : to.slice(1)}
              </Button>
            ))}
          </Stack>
        </Toolbar>
      </AppBar>
      <Container maxWidth="xl" className="page">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/register" element={<FormPage title="Create Account" action="/api/v1/auth/register" />} />
          <Route path="/login" element={<FormPage title="Sign In" action="/api/v1/auth/login" />} />
          <Route path="/products" element={<Products />} />
          <Route path="/categories" element={<Categories />} />
          <Route path="/products/:id" element={<ProductDetails />} />
          <Route path="/cart" element={<Cart />} />
          <Route path="/checkout" element={<Checkout />} />
          <Route path="/payment" element={<Checkout />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/orders/:id" element={<Orders />} />
          <Route path="/shipments" element={<Shipments />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/addresses" element={<Profile />} />
          <Route path="/reviews" element={<ReviewSubmission />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/recommendations" element={<Recommendations />} />
        </Routes>
      </Container>
    </>
  );
}

function Home() {
  return (
    <Grid2 container spacing={2}>
      <Grid2 size={{ xs: 12, md: 8 }}>
        <Typography variant="h3" className="title">Marketplace storefront</Typography>
        <Typography color="text.secondary">Browse seeded products, search categories, add inventory-backed items to a cart and complete simulated checkout.</Typography>
      </Grid2>
      <Grid2 size={{ xs: 12, md: 4 }}>
        <Stack direction="row" spacing={1} flexWrap="wrap">
          <Chip icon={<SearchIcon />} label="Search" />
          <Chip icon={<ShoppingCartIcon />} label="Cart" />
          <Chip icon={<LocalShippingIcon />} label="Tracking" />
          <Chip icon={<RateReviewIcon />} label="Reviews" />
          <Chip icon={<NotificationsIcon />} label="Notifications" />
        </Stack>
      </Grid2>
    </Grid2>
  );
}

function FormPage({ title, action }: { title: string; action: string }) {
  return (
    <Card className="panel">
      <CardContent>
        <Typography variant="h5">{title}</Typography>
        <Grid2 container spacing={2} marginTop={1}>
          <Grid2 size={{ xs: 12, md: 4 }}><TextField fullWidth label="Email" /></Grid2>
          <Grid2 size={{ xs: 12, md: 4 }}><TextField fullWidth label="Password" type="password" /></Grid2>
          <Grid2 size={{ xs: 12, md: 4 }}><TextField fullWidth label="Full name" /></Grid2>
          <Grid2 size={12}><Button variant="contained">Submit to {action}</Button></Grid2>
        </Grid2>
      </CardContent>
    </Card>
  );
}

function Products() {
  const { data, isLoading, isError } = useQuery({ queryKey: ["products"], queryFn: async () => (await api.get("/api/v1/products")).data.data.items });
  if (isLoading) return <Typography>Loading products...</Typography>;
  if (isError) return <Typography color="error">Products could not be loaded.</Typography>;
  return (
    <Stack spacing={2}>
      <TextField label="Search products" InputProps={{ startAdornment: <SearchIcon /> }} />
      <Grid2 container spacing={2}>
        {data.map((product: any) => (
          <Grid2 key={product.id} size={{ xs: 12, sm: 6, md: 3 }}>
            <Card>
              <CardContent>
                <Typography variant="h6">{product.name}</Typography>
                <Typography color="text.secondary">{product.brand}</Typography>
                <Typography>${product.price}</Typography>
                <Button component={Link} to={`/products/${product.id}`}>Details</Button>
              </CardContent>
            </Card>
          </Grid2>
        ))}
      </Grid2>
    </Stack>
  );
}

function Categories() {
  const { data = [] } = useQuery({ queryKey: ["categories"], queryFn: async () => (await api.get("/api/v1/categories")).data.data });
  return <ListPanel title="Category browsing" items={data.map((item: any) => item.name)} />;
}

function ProductDetails() {
  return <ListPanel title="Product details" items={["Images", "Attributes", "Seller", "Inventory", "Rating", "Add to cart"]} />;
}

function Cart() {
  return <ListPanel title="Shopping cart" items={["Active cart", "Quantity updates", "Subtotal", "Checkout validation"]} action="/checkout" />;
}

function Checkout() {
  return <ListPanel title="Checkout and payment simulation" items={["Reserve stock", "Create order", "Process test payment", "Clear cart after success"]} />;
}

function Orders() {
  return <ListPanel title="Order history and details" items={["Pending", "Paid", "Processing", "Shipped", "Delivered", "Cancelled", "Refunded"]} />;
}

function Shipments() {
  return <ListPanel title="Shipment tracking" items={["Tracking number", "Dispatched", "In transit", "Out for delivery", "Delivered"]} />;
}

function Profile() {
  return <ListPanel title="Profile and addresses" items={["Contact information", "Preferences", "Address management", "Protected route"]} />;
}

function ReviewSubmission() {
  return <ListPanel title="Product review submission" items={["Purchased-product validation", "Rating 1-5", "Review text", "Moderation state"]} />;
}

function Notifications() {
  return <ListPanel title="Notification centre" items={["Registration", "Payment success", "Payment failure", "Shipment updates", "Low stock"]} />;
}

function Recommendations() {
  return <ListPanel title="Recommended products" items={["Order history", "Cart activity", "Popular products", "Cold-start fallback"]} />;
}

function ListPanel({ title, items, action }: { title: string; items: string[]; action?: string }) {
  return (
    <Card className="panel">
      <CardContent>
        <Typography variant="h5">{title}</Typography>
        <Stack direction="row" spacing={1} flexWrap="wrap" marginTop={2}>
          {items.map((item) => <Chip key={item} label={item} />)}
        </Stack>
        {action && <Button component={Link} to={action} variant="contained" sx={{ mt: 2 }}>Continue</Button>}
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
