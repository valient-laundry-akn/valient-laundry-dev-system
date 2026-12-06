const { sortOrdersByPriority, generateWhatsAppLink } = require('../src/utils/orderPriority'); 

describe('Valient Laundry Express Priority Sorting Unit Tests', () => { 
  test('Express order must be prioritized at Index 0 (Rank #1)', () => { 
    const mockOrders = [ 
      { id: 101, customer_name: 'Alice', service_type: 'Regular', zone_area: 'Jababeka 1', created_at: '2026-12-05T08:00:00Z' }, 
      { id: 102, customer_name: 'Bob', service_type: 'Express', express_deadline: '2026-12-05T17:00:00Z', zone_area: 'Jababeka 2', created_at: '2026-12-05T09:00:00Z' }, 
      { id: 103, customer_name: 'Charlie', service_type: 'Regular', zone_area: 'Jababeka 1', created_at: '2026-12-05T07:30:00Z' } 
    ]; 
    
    const sorted = sortOrdersByPriority(mockOrders);
    
    expect(sorted.id).toBe(102); 
    expect(sorted.service_type).toBe('Express'); 
  }); 
  
  test('Generates valid $0 cost WhatsApp Deep Link', () => {
    const waUrl = generateWhatsAppLink('081234567890', 'Alice', 101, 'Picked Up'); 
    expect(waUrl).toContain('https://wa.me/081234567890'); 
    expect(waUrl).toContain('Picked%20Up'); 
  }); 
});
