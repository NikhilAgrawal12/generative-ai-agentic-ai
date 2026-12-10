/** Tests for Warehouse and Bin. */

// import static org.junit.Assert.*;
// import org.junit.Test;

// public class TestWarehouse {
//     @Test
//     public void testBinWeightCheck() {
//         Bin b = new Bin(0, 10, 10);
//         b.addItem(new Item("A", 6, 2));
//         assertTrue("should fit B", b.canFit(new Item("B", 4, 2)));
//         assertFalse("should not fit C", b.canFit(new Item("C", 5, 2)));
//     }

//     @Test
//     public void testBinRejectsOverweight() {
//         Bin b = new Bin(0, 5, 10);
//         b.addItem(new Item("A", 3, 1));
//         try {
//             b.addItem(new Item("B", 3, 1));
//             fail("should have thrown");
//         } catch (IllegalArgumentException e) {
//             // expected
//         }
//     }

//     @Test
//     public void testWarehouseCreatesBins() {
//         Warehouse warehouse = new Warehouse(10, 8);
//         Bin b1 = warehouse.createBin();
//         Bin b2 = warehouse.createBin();
//         assertEquals("total bins", 2, warehouse.totalBins());
//         assertTrue("different bin ids", b1.binId != b2.binId);
//     }

//     @Test
//     public void testBinSizeCheck() {
//         Bin b = new Bin(0, 100, 5);
//         b.addItem(new Item("A", 1, 3));
//         boolean result = b.canFit(new Item("B", 1, 3));
//         assertEquals("size check", false, result);
//     }

//     @Test
//     public void testRemainingSizeAccuracy() {
//         Bin b = new Bin(0, 20, 10);
//         b.addItem(new Item("A", 8, 3));
//         int result = b.remainingSize();
//         assertEquals("remaining size", 7, result);
//     }
// }