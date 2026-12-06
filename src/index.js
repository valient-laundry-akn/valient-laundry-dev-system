const express = require('express'); 
const { sortOrdersByPriority, generateWhatsAppLink } = require('./utils/orderPriority'); 

const app = express(); 
const PORT = process.env.PORT || 3000; 

app.use(express.json()); 
// In-memory Database Store 
let orders = [ 
  {
    id: 1, 
    customer_name: 'Budi Santoso', 
    phone_number: '628123456789', 
    service_type: 'Regular', 
    zone_area: 'Jababeka 1', 
    status: 'Pending Pickup', 
    created_at: '2026-12-05T08:00:00Z' 
  }, 
  { 
    id: 2, 
    customer_name: 'Siti Rahma', 
    phone_number: '628987654321', 
    service_type: 'Express', 
    express_deadline: '2026-12-05T17:00:00Z', 
    zone_area: 'Jababeka 2', 
    status: 'In Laundry Process', 
    created_at: '2026-12-05T09:15:00Z' 
  }
]; 

// 1. System Health Check 
app.get('/api/health', (req, res) => {
  res.status(200).json({ status: 'UP', service: 'Valient Laundry Dispatcher System v1.0' }); 
});

// 2. Fetch Prioritized Courier Task Queue 
app.get('/api/orders/priority', (req, res) => { 
  const sortedQueue = sortOrdersByPriority(orders); 
  res.status(200).json({ 
    total_orders: sortedQueue.length, 
    express_count: sortedQueue.filter(o => o.service_type === 'Express').length, 
    queue: sortedQueue }); 
});

// 3. Create New Order (Admin Dispatcher) 
app.post('/api/orders', (req, res) => { 
  const { customer_name, phone_number, service_type, zone_area } = req.body; 
  if (!customer_name || !phone_number || !service_type || !zone_area) { 
    return res.status(400).json({ error: 'Missing required order fields.' }); 
  }
  
  const newOrder = { 
    id: orders.length + 1, 
    customer_name, 
    phone_number, 
    service_type, 
    express_deadline: service_type === 'Express' ? '2026-12-05T17:00:00Z' : null, 
    zone_area, 
    status: 'Pending Pickup',
    created_at: new Date().toISOString()
  }; 
  
  orders.push(newOrder); res.status(201).json({ message: 'Order created successfully.', order: newOrder }); 
}); 

// 4. Update Order Status & Generate WA Deep Link
app.patch('/api/orders/:id/status', (req, res) => {
  const orderId = parseInt(req.params.id); 
  const { status } = req.body; 
  const order = orders.find(o => o.id === orderId); 
  if (!order) { 
    return res.status(404).json({ error: 'Order not found.' }); 
  } 
  
  order.status = status; 
  const waNotificationUrl = generateWhatsAppLink(
    order.phone_number,
    order.customer_name, 
    order.id,
    order.status 
  );
  
  res.status(200).json({
    message: 'Order status updated successfully.', 
    order,
    whatsapp_notification_link: waNotificationUrl 
  });
});

if (require.main === module) { 
  app.listen(PORT, () => { 
    console.log(`Valient Laundry Server running on port ${PORT}`); 
  });
} 

module.exports = app;
