import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./auth";
import Layout from "./components/Layout";
import Account from "./pages/Account";
import Confirmation from "./pages/Confirmation";
import Dashboard from "./pages/Dashboard";
import EditWebinar from "./pages/EditWebinar";
import Home from "./pages/Home";
import Login from "./pages/Login";
import OrganizerPublic from "./pages/OrganizerPublic";
import Register from "./pages/Register";
import Registrations from "./pages/Registrations";
import ResetConfirm from "./pages/ResetConfirm";
import ResetRequest from "./pages/ResetRequest";
import WebinarPage from "./pages/WebinarPage";
import "./styles.css";

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Home />} />
            <Route path="/w/:slug" element={<WebinarPage />} />
            <Route path="/w/:slug/confirmed" element={<Confirmation />} />
            <Route path="/org/:id" element={<OrganizerPublic />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/reset" element={<ResetRequest />} />
            <Route path="/reset/:uid/:token" element={<ResetConfirm />} />
            <Route path="/account" element={<Account />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/dashboard/new" element={<EditWebinar />} />
            <Route path="/dashboard/edit/:id" element={<EditWebinar />} />
            <Route path="/dashboard/registrations/:id" element={<Registrations />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  </React.StrictMode>
);
