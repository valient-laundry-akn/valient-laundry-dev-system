/** 
*Express Priority Queue & Route Clustering Algorithm 
* Valient Laundry Centralized Dispatch System 
*/ 

function sortOrdersByPriority(orders) {
  if (!Array.isArray(orders)) return []; 
  return [...orders].sort((a, b) => { 
    // Rule 1: Express orders take absolute top priority (Deadline 17:00 WIB) 
    if (a.service_type === 'Express' && b.service_type !== 'Express') return -1; 
    if (a.service_type !== 'Express' && b.service_type === 'Express') return 1; 
    // Rule 2: If both are Express, sort by earlier Express deadline 
    if (a.service_type === 'Express' && b.service_type === 'Express') { 
      return new Date(a.express_deadline) - new Date(b.express_deadline); 
    } 
    // Rule 3: Group Regular orders by Zone Area to prevent fuel waste
    if (a.zone_area !== b.zone_area) { 
      return a.zone_area.localeCompare(b.zone_area);
    } 
    // Rule 4: FIFO order creation timestamp 
    return new Date(a.created_at) - new Date(b.created_at); 
  });
} 

function generateWhatsAppLink(phoneNumber, customerName, orderId, status) { 
  const cleanPhone = phoneNumber.replace(/[^0-9]/g, '');
  const message = `Hello ${customerName}, your Valient Laundry order #${orderId} status has been updated to: *${status}*. Thank you!`; 
  return `https://wa.me/${cleanPhone}?text=${encodeURIComponent(message)}`; 
  } 
  
module.exports = { 
sortOrdersByPriority, 
generateWhatsAppLink 
};
