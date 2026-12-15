import json
import glob
import random
import os
import shutil

def verify_sample(data: dict) -> bool:
    """Kiểm tra tính hợp lệ kỹ thuật của từng file JSON"""
    try:
        # 1. Kiểm tra chuỗi giá đủ 5 phiên
        prices = data.get("market_data", {}).get("price_sequence_5d", [])
        if len(prices) != 5:
            return False
            
        # 2. Kiểm tra nhãn ground truth hợp lệ
        label = data.get("market_data", {}).get("ground_truth", {}).get("label")
        if label not in ["rise", "fall"]:
            return False
            
        # 3. Kiểm tra mảng tin tức không rỗng
        articles = data.get("text_data", {}).get("articles_or_posts", [])
        if len(articles) == 0:
            return False
            
        return True
    except Exception:
        return False

def balance_and_export(target_total: int = 300, output_dir: str = "final_dataset_balanced"):
    # Cố định seed để đảm bảo tính tái lập
    random.seed(42)
    
    raw_files = glob.glob("dataset/*.json")
    print(f"-> Tổng số file thô quét được: {len(raw_files)}")
    
    clean_rise, clean_fall = [], []
    noisy_rise, noisy_fall = [], []
    seen_pairs = set()
    invalid_count = 0
    
    for fpath in raw_files:
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            invalid_count += 1
            continue
            
        if not verify_sample(data):
            invalid_count += 1
            continue
            
        ticker = data.get("metadata", {}).get("ticker")
        target_date = data.get("metadata", {}).get("target_date")
        pair_key = (ticker, target_date)
        
        # Bỏ qua nếu bị trùng lặp cùng mã và ngày
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)
        
        subset = data.get("metadata", {}).get("subset", "clean")
        label = data["market_data"]["ground_truth"]["label"]
        
        if subset == "clean":
            if label == "rise": clean_rise.append(fpath)
            else: clean_fall.append(fpath)
        else:
            if label == "rise": noisy_rise.append(fpath)
            else: noisy_fall.append(fpath)
            
    print(f"-> Số file không hợp lệ/bỏ qua: {invalid_count}")
    print("\n--- PHÂN BỔ MẪU HỢP LỆ ---")
    print(f"Clean : {len(clean_rise)} Rise | {len(clean_fall)} Fall (Tối đa {min(len(clean_rise), len(clean_fall)) * 2} mẫu cân bằng)")
    print(f"Noisy : {len(noisy_rise)} Rise | {len(noisy_fall)} Fall (Tối đa {min(len(noisy_rise), len(noisy_fall)) * 2} mẫu cân bằng)")
    
    max_clean_pairs = min(len(clean_rise), len(clean_fall))
    max_noisy_pairs = min(len(noisy_rise), len(noisy_fall))
    
    # Tính số cặp theo tỷ lệ 80% Clean - 20% Noisy dựa trên target_total
    ideal_clean_pairs = int(target_total * 0.8 // 2)
    ideal_noisy_pairs = int(target_total * 0.2 // 2)
    
    k_clean = min(max_clean_pairs, ideal_clean_pairs)
    k_noisy = min(max_noisy_pairs, ideal_noisy_pairs)
    
    # Nếu Noisy thiếu, cố gắng bù thêm bằng Clean nếu Clean còn dư
    total_selected_pairs = k_clean + k_noisy
    if total_selected_pairs * 2 < target_total and max_clean_pairs > k_clean:
        extra_needed = (target_total // 2) - total_selected_pairs
        k_clean += min(max_clean_pairs - k_clean, extra_needed)
        
    actual_total = (k_clean + k_noisy) * 2
    print(f"\n-> Kế hoạch lấy mẫu:")
    print(f"   Clean: {k_clean} Rise + {k_clean} Fall = {k_clean * 2} mẫu")
    print(f"   Noisy: {k_noisy} Rise + {k_noisy} Fall = {k_noisy * 2} mẫu")
    print(f"   Tổng xuất: {actual_total} mẫu (Tỷ lệ Rise/Fall = 50%/50%)")
    
    if actual_total == 0:
        print("Lỗi: Không đủ dữ liệu để tạo tập cân bằng.")
        return
        
    selected_files = (
        random.sample(clean_rise, k_clean) +
        random.sample(clean_fall, k_clean) +
        random.sample(noisy_rise, k_noisy) +
        random.sample(noisy_fall, k_noisy)
    )
    
    # Xáo trộn ngẫu nhiên thứ tự các mẫu
    random.shuffle(selected_files)
    
    # Dọn dẹp thư mục đích trước khi ghi mới
    if os.path.exists(output_dir):
        shutil.rmtree(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    # Ghi file mới và đồng bộ lại sample_id bên trong
    for idx, fpath in enumerate(selected_files):
        new_sample_id = f"sample_{idx+1:03d}"
        new_filename = f"{new_sample_id}.json"
        
        with open(fpath, "r", encoding="utf-8") as f_in:
            sample_data = json.load(f_in)
            
        sample_data["metadata"]["sample_id"] = new_sample_id
        
        out_path = os.path.join(output_dir, new_filename)
        with open(out_path, "w", encoding="utf-8") as f_out:
            json.dump(sample_data, f_out, indent=2, ensure_ascii=False)
            
    print(f"\n=> Đã xuất thành công {actual_total} file chuẩn hóa vào thư mục: {output_dir}/")

if __name__ == "__main__":
    # Đặt target_total=300 (hoặc số lượng bạn mong muốn)
    balance_and_export(target_total=300, output_dir="final_dataset_balanced")