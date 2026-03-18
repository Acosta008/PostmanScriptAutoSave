from flask import Flask, request, jsonify
import mysql.connector
import uuid

app = Flask(__name__)

db_config = {
    'host': 'localhost',
    'user': '',
    'password': '',
    'database': 'qe_reports',
    'port': 3306
}

def translate_type(pax_type):
    mapping = {'ADT': 'Adulto', 'CHD': 'Niño', 'INF': 'Infante'}
    return mapping.get(pax_type, str(pax_type))

def translate_gender(gender):
    mapping = {'Female': 'Femenino', 'Male': 'Masculino'}
    return mapping.get(gender, str(gender))

@app.route('/api/save-booking', methods=['POST'])
def save_booking():
    data = request.json
    
    booking_data = data.get('booking', {})
    passengers_data = data.get('passengers', [])
    services_data = data.get('services', [])
    
    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()

        print(f"📥 Procesando reserva PNR: {booking_data.get('pnr')}")

        execution_id = str(uuid.uuid4())
        id_scenario = "16"

        insert_booking_query = """
            INSERT INTO booking (
                execution_id, id_scenario, browser, username, password, 
                departure_date, return_date, language, pos, flight_type, 
                origin, destination, adt_number, tng_number, chd_number, 
                inf_number, departure_fare, return_fare, service, seat, 
                payment_method, payment_method_variation, card_number, month, year, 
                cvv, installments, email, v_holder_name, v_holder_lastname, 
                voucher1_currency, voucher1, voucher1_pin, voucher2_currency, voucher2, 
                voucher2_pin, wci_scenario_name, wci_payment_method, wci_payment_method_variation, 
                pnr, post_office_id, result, booking_stops, departure_cabin, 
                return_cabin, name_project
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s, %s
            )
        """
        
        booking_values = (
            execution_id, id_scenario, None, None, None,
            str(booking_data.get('departure_date', '')), None, 'Español', 'Colombia', 'OW',
            str(booking_data.get('origin', '')), str(booking_data.get('destination', '')),
            str(booking_data.get('adt_number', '0')), '0', str(booking_data.get('chd_number', '0')),
            str(booking_data.get('inf_number', '0')), 'flex', None, None, None,
            'Regular card', 'Regular card', str(booking_data.get('card_number', '')), '12', '27',
            '123', None, str(booking_data.get('email', '')), None, None,
            None, None, None, None, None,
            None, 'test_scenario16_wci', None, None,
            str(booking_data.get('pnr', '')), 'MADAV08LL', 'PASSED', None, '',
            '', 'Regresion_WCI_probes'
        )
        
        cursor.execute(insert_booking_query, booking_values)
        booking_id = cursor.lastrowid
        print(f"✅ Booking guardado con ID: {booking_id}")

        passenger_ids = []
        if passengers_data:
            insert_pax_query = """
                INSERT INTO booking_passengers (
                    booking_id, passenger_type, first_name, second_name, first_last_name, 
                    second_last_name, birth_date, gender, nationality, document_type, 
                    document_number, frequent_flyer, frequent_flyer_number, holder_prefix, 
                    holder_telephone_number, holder_email
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            for pax in passengers_data:
                pax_values = (
                    str(booking_id),
                    translate_type(pax.get('passenger_type')),
                    str(pax.get('first_name', '')),
                    '',
                    str(pax.get('first_last_name', '')),
                    '',
                    str(pax.get('birth_date', '')),
                    translate_gender(pax.get('gender')),
                    str(pax.get('nationality', '')),
                    None, None,
                    '0', '', '', '', ''
                )
                cursor.execute(insert_pax_query, pax_values)
                passenger_ids.append(cursor.lastrowid)
            print(f"✅ {len(passengers_data)} pasajero(s) guardado(s).")

        if services_data:
            id_passenger_asignado = passenger_ids[0] if passenger_ids else None
            
            insert_srv_query = """
                INSERT INTO booking_services (
                    booking_id, id_passenger, category_service, name_service, quantity, is_departure
                ) VALUES (%s, %s, %s, %s, %s, %s)
            """
            for srv in services_data:
                srv_values = (
                    str(booking_id),
                    str(id_passenger_asignado) if id_passenger_asignado else None,
                    'serviceButtonTypeBaggage',
                    'Equipaje de bodega (23 kg)',
                    str(srv.get('quantity', '1')),
                    '1'
                )
                cursor.execute(insert_srv_query, srv_values)
            print(f"✅ {len(services_data)} servicio(s) guardado(s).")

        conn.commit()
        return jsonify({'success': True, 'message': 'Reserva guardada exitosamente', 'bookingId': booking_id}), 200

    except Exception as e:
        if conn and conn.is_connected():
            conn.rollback()
        print(f"❌ Error guardando en BD: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500
        
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

if __name__ == '__main__':
    print('🚀 Servidor intermediario corriendo en http://localhost:3000')
    app.run(port=3000, debug=False)