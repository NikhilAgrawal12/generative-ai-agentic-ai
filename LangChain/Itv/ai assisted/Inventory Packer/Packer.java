/** You'll implement this. */

import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Packer {
    public Warehouse warehouse;

    public Packer(Warehouse warehouse) {
        this.warehouse = warehouse;
    }

    public Map<String, Integer> pack(List<Item> items) {

        Map<String, Integer> result = new HashMap<>();
        Bin currentBin = warehouse.createBin();

        for (Item item : items) {

            if (!currentBin.canFit(item)) {
                currentBin = warehouse.createBin();
            }
            currentBin.addItem(item);
            result.put(item.name, currentBin.binId);
        }
        
        return result;
    }
}
